#!/usr/bin/env python3
"""Validate CapsLock Lite plugin registry, plugin manifests and icons."""

import datetime
import hashlib
import json
import math
import os
import re
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "plugins.json"
TEMPLATE = ROOT / "examples" / "plugin-template"

OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})$")
REPO_RE = re.compile(r"^capslocklite-plugin-[a-z0-9]+(?:-[a-z0-9]+)*$")
PLUGIN_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*(?:\.[a-z0-9][a-z0-9_-]*)+$")
VERSION_RE = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
TAG_RE = re.compile(r"^v((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
ADDED_AT_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$")
GITHUB_REPO_RE = re.compile(r"^https://github\.com/([A-Za-z0-9][A-Za-z0-9-]{0,38})/([A-Za-z0-9._-]+)$")

MAX_PLUGINS = 500
MAX_MANIFEST_BYTES = 64 * 1024
MAX_SOURCE_BYTES = 512 * 1024
MAX_ICON_BYTES = 256 * 1024
API_TIMEOUT = 25

class ValidationError(Exception):
    pass

def _pairs_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValidationError("duplicate JSON key: " + key)
        result[key] = value
    return result

def load_json_text(text, label):
    try:
        return json.loads(text, object_pairs_hook=_pairs_no_duplicates)
    except ValidationError:
        raise
    except Exception as exc:
        raise ValidationError(label + ": invalid JSON: " + str(exc))

def github_api(url):
    headers = {
        "User-Agent": "CapsLockLite-Market-Validator",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=API_TIMEOUT) as resp:
            raw = resp.read(2 * 1024 * 1024 + 1)
            if len(raw) > 2 * 1024 * 1024:
                raise ValidationError("GitHub API response too large: " + url)
            return resp.status, json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read(500).decode("utf-8", "replace")
        except Exception:
            pass
        raise ValidationError("GitHub API %s for %s: %s" % (exc.code, url, body.strip()))
    except urllib.error.URLError as exc:
        raise ValidationError("GitHub API request failed for %s: %s" % (url, exc.reason))
    except json.JSONDecodeError as exc:
        raise ValidationError("GitHub API returned invalid JSON for %s: %s" % (url, exc))

def fetch_raw(url, max_bytes, allow_not_found=False):
    req = urllib.request.Request(url, headers={"User-Agent": "CapsLockLite-Market-Validator"})
    try:
        with urllib.request.urlopen(req, timeout=API_TIMEOUT) as resp:
            declared = resp.headers.get("Content-Length")
            if declared and declared.isdigit() and int(declared) > max_bytes:
                raise ValidationError("file exceeds %d bytes: %s" % (max_bytes, url))
            chunks = []
            total = 0
            while True:
                chunk = resp.read(32768)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    raise ValidationError("file exceeds %d bytes: %s" % (max_bytes, url))
                chunks.append(chunk)
            return 200, b"".join(chunks)
    except urllib.error.HTTPError as exc:
        if allow_not_found and exc.code == 404:
            return 404, b""
        raise ValidationError("HTTP %s for %s" % (exc.code, url))
    except urllib.error.URLError as exc:
        raise ValidationError("request failed for %s: %s" % (url, exc.reason))

def parse_png(data, label):
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValidationError(label + ": not a PNG file")
    length = struct.unpack(">I", data[8:12])[0]
    chunk_type = data[12:16]
    if length != 13 or chunk_type != b"IHDR":
        raise ValidationError(label + ": missing PNG IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if width != height:
        raise ValidationError(label + ": icon must be square, got %dx%d" % (width, height))
    if width < 48 or width > 512:
        raise ValidationError(label + ": icon size must be 48-512 px, got %d" % width)

def validate_manifest(manifest, label, expected_name=None, expected_version=None):
    if not isinstance(manifest, dict):
        raise ValidationError(label + ": manifest must be a JSON object")
    required = {
        "schema_version", "id", "name", "version", "author",
        "description", "license", "min_host_version", "source_sha256",
    }
    allowed = required | {"icon_sha256"}
    keys = set(manifest.keys())
    missing = sorted(required - keys)
    extra = sorted(keys - allowed)
    if missing:
        raise ValidationError(label + ": missing manifest fields: " + ", ".join(missing))
    if extra:
        raise ValidationError(label + ": unknown manifest fields: " + ", ".join(extra))
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        raise ValidationError(label + ": schema_version must be 1")
    for field, low, high in (("id", 1, 64), ("name", 1, 60), ("author", 1, 60),
                             ("description", 1, 160), ("license", 1, 40),
                             ("version", 1, 20), ("min_host_version", 1, 20)):
        value = manifest.get(field)
        if not isinstance(value, str) or not (low <= len(value) <= high):
            raise ValidationError(label + ": invalid " + field)
        if any(ch in value for ch in "\r\n\t"):
            raise ValidationError(label + ": " + field + " must be single-line")
    if not PLUGIN_ID_RE.match(manifest["id"]):
        raise ValidationError(label + ": invalid plugin id")
    if not VERSION_RE.match(manifest["version"]):
        raise ValidationError(label + ": version must be MAJOR.MINOR.PATCH")
    if not VERSION_RE.match(manifest["min_host_version"]):
        raise ValidationError(label + ": min_host_version must be MAJOR.MINOR.PATCH")
    if expected_version is not None and manifest["version"] != expected_version:
        raise ValidationError(label + ": version does not match Release tag")
    if expected_name is not None and manifest["name"] != expected_name:
        raise ValidationError(label + ": name does not match plugins.json")
    if not isinstance(manifest["source_sha256"], str) or not SHA_RE.match(manifest["source_sha256"]):
        raise ValidationError(label + ": source_sha256 must be 64 lowercase hex characters")
    if "icon_sha256" in manifest:
        value = manifest["icon_sha256"]
        if not isinstance(value, str) or not SHA_RE.match(value):
            raise ValidationError(label + ": icon_sha256 must be 64 lowercase hex characters")
    return manifest

def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

def _only_keys(obj, allowed, label):
    extra = sorted(set(obj.keys()) - set(allowed))
    if extra:
        raise ValidationError(label + ": unknown fields: " + ", ".join(extra))

def validate_icon(icon, label):
    """Validate the geometry-only vector icon embedded in a registry entry."""
    if not isinstance(icon, dict):
        raise ValidationError(label + ": icon must be an object")
    _only_keys(icon, ("viewBox", "stroke", "shapes"), label + ".icon")
    view_box = icon.get("viewBox", 64)
    if type(view_box) is not int or not (24 <= view_box <= 128):
        raise ValidationError(label + ": icon.viewBox must be an integer from 24 to 128")
    stroke = icon.get("stroke", 4.2)
    if not _number(stroke) or not (1 <= stroke <= 8):
        raise ValidationError(label + ": icon.stroke must be a number from 1 to 8")
    shapes = icon.get("shapes")
    if not isinstance(shapes, list) or not (1 <= len(shapes) <= 64):
        raise ValidationError(label + ": icon.shapes must contain 1-64 shapes")
    total_points = 0
    for index, shape in enumerate(shapes):
        shape_label = label + ".icon.shapes[%d]" % index
        if not isinstance(shape, dict):
            raise ValidationError(shape_label + ": shape must be an object")
        kind = shape.get("type")
        if kind not in ("line", "polygon", "circle", "rect", "arc"):
            raise ValidationError(shape_label + ": unsupported shape type")
        paint = shape.get("paint", "stroke")
        if paint not in ("stroke", "tint", "solid"):
            raise ValidationError(shape_label + ": paint must be stroke, tint or solid")
        if "width" in shape:
            width = shape["width"]
            if not _number(width) or not (1 <= width <= 14):
                raise ValidationError(shape_label + ": width must be a number from 1 to 14")
        if kind in ("line", "polygon"):
            _only_keys(shape, ("type", "points", "paint", "width"), shape_label)
            if kind == "line" and paint != "stroke":
                raise ValidationError(shape_label + ": line only supports stroke paint")
            points = shape.get("points")
            minimum = 3 if kind == "polygon" else 2
            if not isinstance(points, list) or not (minimum <= len(points) <= 64):
                raise ValidationError(shape_label + ": invalid points count")
            for point in points:
                if (not isinstance(point, list) or len(point) != 2
                        or not _number(point[0]) or not _number(point[1])
                        or not (0 <= point[0] <= view_box) or not (0 <= point[1] <= view_box)):
                    raise ValidationError(shape_label + ": point must lie inside viewBox")
            total_points += len(points)
        elif kind == "circle":
            _only_keys(shape, ("type", "cx", "cy", "r", "paint", "width"), shape_label)
            cx, cy, radius = shape.get("cx"), shape.get("cy"), shape.get("r")
            if not _number(cx) or not _number(cy) or not _number(radius):
                raise ValidationError(shape_label + ": invalid circle fields")
            if radius < 0.5 or radius > view_box / 2.0 or cx < radius or cx > view_box - radius or cy < radius or cy > view_box - radius:
                raise ValidationError(shape_label + ": circle outside viewBox")
        elif kind == "rect":
            _only_keys(shape, ("type", "x", "y", "w", "h", "r", "paint", "width"), shape_label)
            x, y, w, h = shape.get("x"), shape.get("y"), shape.get("w"), shape.get("h")
            radius = shape.get("r", 0)
            if not all(_number(v) for v in (x, y, w, h, radius)):
                raise ValidationError(shape_label + ": invalid rect fields")
            if w <= 0 or h <= 0 or x < 0 or y < 0 or x + w > view_box or y + h > view_box or radius < 0 or radius > min(w, h) / 2.0:
                raise ValidationError(shape_label + ": rect outside viewBox or invalid corner radius")
        elif kind == "arc":
            _only_keys(shape, ("type", "cx", "cy", "r", "start", "sweep", "paint", "width"), shape_label)
            cx, cy, radius, start, sweep = shape.get("cx"), shape.get("cy"), shape.get("r"), shape.get("start"), shape.get("sweep")
            if not all(_number(v) for v in (cx, cy, radius, start, sweep)):
                raise ValidationError(shape_label + ": invalid arc fields")
            if paint != "stroke" or radius < 0.5 or radius > view_box / 2.0 or cx < radius or cx > view_box - radius or cy < radius or cy > view_box - radius or start < -360 or start > 360 or sweep < 1 or sweep > 360:
                raise ValidationError(shape_label + ": arc outside viewBox or unsupported paint")
    if total_points > 256:
        raise ValidationError(label + ": icon has too many points (max 256)")
    return icon

def validate_registry(data):
    if not isinstance(data, dict):
        raise ValidationError("plugins.json: top level must be an object")
    if set(data.keys()) != {"schema_version", "plugins"}:
        raise ValidationError("plugins.json: only schema_version and plugins are allowed")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValidationError("plugins.json: schema_version must be 1")
    plugins = data["plugins"]
    if not isinstance(plugins, list):
        raise ValidationError("plugins.json: plugins must be an array")
    if len(plugins) > MAX_PLUGINS:
        raise ValidationError("plugins.json: too many plugins (max %d)" % MAX_PLUGINS)
    seen_names = {}
    seen_repos = {}
    entries = []
    for index, item in enumerate(plugins):
        label = "plugins[%d]" % index
        if not isinstance(item, dict) or set(item.keys()) != {"name", "repo", "added_at", "icon"}:
            raise ValidationError(label + ": each plugin must contain name, repo, added_at and icon")
        name = item["name"]
        repo = item["repo"]
        added_at = item["added_at"]
        validate_icon(item["icon"], label)
        if not isinstance(name, str) or not (1 <= len(name) <= 60) or any(ch in name for ch in "\r\n\t") or name != name.strip():
            raise ValidationError(label + ": name must be 1-60 trimmed single-line characters")
        if not isinstance(repo, str):
            raise ValidationError(label + ": repo must be a string")
        if not isinstance(added_at, str) or not ADDED_AT_RE.match(added_at):
            raise ValidationError(label + ": added_at must be UTC time formatted YYYY-MM-DDTHH:MM:SSZ")
        try:
            datetime.datetime.strptime(added_at, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            raise ValidationError(label + ": added_at is not a valid UTC date-time")
        match = GITHUB_REPO_RE.match(repo)
        if not match:
            raise ValidationError(label + ": repo must be https://github.com/<owner>/<repo>")
        owner, repo_name = match.group(1), match.group(2)
        if not OWNER_RE.match(owner):
            raise ValidationError(label + ": invalid GitHub owner")
        if not REPO_RE.match(repo_name) or len(repo_name) > 60:
            raise ValidationError(label + ": repository name must match capslocklite-plugin-<slug> with length <= 60")
        name_key = name.casefold()
        repo_key = (owner + "/" + repo_name).casefold()
        if name_key in seen_names:
            raise ValidationError(label + ": duplicate plugin name (also at plugins[%d])" % seen_names[name_key])
        if repo_key in seen_repos:
            raise ValidationError(label + ": duplicate repository (also at plugins[%d])" % seen_repos[repo_key])
        seen_names[name_key] = index
        seen_repos[repo_key] = index
        entries.append((name, owner, repo_name, repo, added_at))
    return entries

def validate_entry(name, owner, repo_name, repo):
    label = name + " (" + repo + ")"
    status, meta = github_api("https://api.github.com/repos/" + owner + "/" + repo_name)
    if status != 200:
        raise ValidationError(label + ": repository metadata request failed")
    if meta.get("private") or meta.get("archived") or meta.get("disabled"):
        raise ValidationError(label + ": repository must be public, enabled and not archived")
    full_name = meta.get("full_name", "")
    if full_name.casefold() != (owner + "/" + repo_name).casefold():
        raise ValidationError(label + ": GitHub returned a different repository identity")
    status, release = github_api("https://api.github.com/repos/" + owner + "/" + repo_name + "/releases/latest")
    if status != 200:
        raise ValidationError(label + ": no published GitHub Release")
    if release.get("draft") or release.get("prerelease"):
        raise ValidationError(label + ": latest Release must not be draft or prerelease")
    tag = release.get("tag_name", "")
    tag_match = TAG_RE.match(tag) if isinstance(tag, str) else None
    if not tag_match:
        raise ValidationError(label + ": Release tag must be vMAJOR.MINOR.PATCH")
    version = tag_match.group(1)
    encoded_tag = urllib.parse.quote(tag, safe="")
    base = "https://raw.githubusercontent.com/%s/%s/%s/" % (owner, repo_name, encoded_tag)
    _, manifest_bytes = fetch_raw(base + "plugin.json", MAX_MANIFEST_BYTES)
    manifest = load_json_text(manifest_bytes.decode("utf-8-sig"), label + " plugin.json")
    validate_manifest(manifest, label, expected_name=name, expected_version=version)
    _, source_bytes = fetch_raw(base + "plugin.cs", MAX_SOURCE_BYTES)
    if not source_bytes:
        raise ValidationError(label + ": plugin.cs is empty")
    try:
        source_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValidationError(label + ": plugin.cs must be valid UTF-8")
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    if source_hash != manifest["source_sha256"]:
        raise ValidationError(label + ": plugin.cs SHA-256 does not match source_sha256")
    icon_status, icon_bytes = fetch_raw(base + "icon.png", MAX_ICON_BYTES, allow_not_found=True)
    if icon_status == 200:
        if "icon_sha256" not in manifest:
            raise ValidationError(label + ": icon.png exists but plugin.json has no icon_sha256")
        parse_png(icon_bytes, label + " icon.png")
        if hashlib.sha256(icon_bytes).hexdigest() != manifest["icon_sha256"]:
            raise ValidationError(label + ": icon.png SHA-256 does not match icon_sha256")
    elif "icon_sha256" in manifest:
        raise ValidationError(label + ": plugin.json has icon_sha256 but icon.png is missing")
    return manifest["id"].casefold(), manifest["id"]

def validate_template():
    manifest_path = TEMPLATE / "plugin.json"
    source_path = TEMPLATE / "plugin.cs"
    label = "plugin-template"
    if not manifest_path.is_file() or not source_path.is_file():
        raise ValidationError(label + ": missing plugin.json or plugin.cs")
    manifest = load_json_text(manifest_path.read_text(encoding="utf-8-sig"), label + " plugin.json")
    validate_manifest(manifest, label)
    source = source_path.read_bytes()
    if hashlib.sha256(source).hexdigest() != manifest["source_sha256"]:
        raise ValidationError(label + ": template source_sha256 is out of date")
    icon_path = TEMPLATE / "icon.png"
    if icon_path.is_file():
        if "icon_sha256" not in manifest:
            raise ValidationError(label + ": template icon.png exists without icon_sha256")
        icon = icon_path.read_bytes()
        if len(icon) > MAX_ICON_BYTES:
            raise ValidationError(label + ": template icon.png is too large")
        parse_png(icon, label + " icon.png")
        if hashlib.sha256(icon).hexdigest() != manifest["icon_sha256"]:
            raise ValidationError(label + ": template icon_sha256 mismatch")
    elif "icon_sha256" in manifest:
        raise ValidationError(label + ": template icon_sha256 set without icon.png")
    return manifest["id"]

def validate_icon_files(registry):
    icons_dir = ROOT / "icons"
    checked = 0
    for index, item in enumerate(registry["plugins"]):
        repo_name = item["repo"].rsplit("/", 1)[-1]
        slug = repo_name[len("capslocklite-plugin-"):]
        icon_path = icons_dir / (slug + ".json")
        label = "icons/%s.json" % slug
        if not icon_path.is_file():
            raise ValidationError(label + ": missing icon source for plugins[%d]" % index)
        source_icon = load_json_text(icon_path.read_text(encoding="utf-8-sig"), label)
        validate_icon(source_icon, label)
        if source_icon != item["icon"]:
            raise ValidationError(label + ": embedded icon differs; run python3 tools/sync_icons.py")
        checked += 1
    print("Icons: OK (%d source files match plugins.json)" % checked)


def main():
    errors = []
    try:
        registry = load_json_text(REGISTRY.read_text(encoding="utf-8-sig"), "plugins.json")
        entries = validate_registry(registry)
        validate_icon_files(registry)
    except Exception as exc:
        print("ERROR: " + str(exc))
        return 1
    try:
        validate_template()
        print("Template: OK")
    except Exception as exc:
        errors.append("template: " + str(exc))
    ids = {}
    for name, owner, repo_name, repo, added_at in entries:
        try:
            plugin_id, original_id = validate_entry(name, owner, repo_name, repo)
            if plugin_id in ids:
                raise ValidationError("plugin id duplicates " + ids[plugin_id] + ": " + original_id)
            ids[plugin_id] = original_id
            print("OK: %s -> %s" % (name, repo))
        except Exception as exc:
            errors.append(str(exc))
    if errors:
        print("\nValidation failed:")
        for error in errors:
            print(" - " + error)
        return 1
    print("Validated %d plugin(s) successfully." % len(entries))
    return 0

if __name__ == "__main__":
    sys.exit(main())
