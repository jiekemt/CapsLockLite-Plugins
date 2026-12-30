#!/usr/bin/env python3
"""Official scheduled crawler for the self-contained market registry.

--sync records stars and reports newer releases as pending review without
changing any approved version fields. --approve REPO --version X.Y.Z writes
one explicitly reviewed version into plugins.json.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate_registry as vr  # noqa: E402

API = "https://api.github.com"
RAW = "https://raw.githubusercontent.com"
MAX_API_BYTES = 2 * 1024 * 1024
TIMEOUT = 30
FULL_NAME_RE = re.compile(r"^([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))/(capslocklite-plugin-[a-z0-9]+(?:-[a-z0-9]+)*)$")

# Beijing time is fixed UTC+8 (no daylight saving); using a fixed offset
# avoids depending on tzdata being installed on Windows or CI images.
BEIJING_TZ = timezone(timedelta(hours=8))


class NotFound(Exception):
    pass


def log(message):
    print(message, flush=True)


def token_from_env():
    return os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""


def request_bytes(url, token, accept, limit):
    headers = {
        "User-Agent": "CapsLockLite-Market-Sync",
        "Accept": accept,
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    last_error = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
                declared = response.headers.get("Content-Length")
                if declared and declared.isdigit() and int(declared) > limit:
                    raise vr.ValidationError("response exceeds %d bytes: %s" % (limit, url))
                chunks = []
                total = 0
                while True:
                    chunk = response.read(32768)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > limit:
                        raise vr.ValidationError("response exceeds %d bytes: %s" % (limit, url))
                    chunks.append(chunk)
                return b"".join(chunks)
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                raise NotFound("404 " + url)
            body = ""
            try:
                body = exc.read(500).decode("utf-8", "replace").strip()
            except Exception:
                pass
            if exc.code in (429, 500, 502, 503, 504) and attempt < 3:
                last_error = "HTTP %d %s" % (exc.code, body)
                time.sleep(2 * (attempt + 1))
                continue
            raise vr.ValidationError("HTTP %d for %s: %s" % (exc.code, url, body))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = str(exc)
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
                continue
            raise vr.ValidationError("request failed for %s: %s" % (url, exc))
    raise vr.ValidationError("request failed for %s: %s" % (url, last_error))


def github_json(url, token):
    raw = request_bytes(url, token, "application/vnd.github+json", MAX_API_BYTES)
    return json.loads(raw.decode("utf-8"))


def fetch_repo_meta(owner, repo_name, token):
    meta = github_json(API + "/repos/" + owner + "/" + repo_name, token)
    if not isinstance(meta, dict):
        raise vr.ValidationError("repository metadata is not an object")
    if meta.get("private") or meta.get("archived") or meta.get("disabled"):
        raise vr.ValidationError("repository is private, archived or disabled")
    full_name = str(meta.get("full_name", ""))
    if full_name.casefold() != (owner + "/" + repo_name).casefold():
        raise vr.ValidationError("GitHub returned a different repository identity")
    stars = meta.get("stargazers_count")
    if type(stars) is not int or not (0 <= stars <= vr.MAX_STARS):
        raise vr.ValidationError("repository stars are missing or invalid")
    return stars


def fetch_release(owner, repo_name, token, version=None):
    suffix = "/releases/latest" if version is None else "/releases/tags/v" + urllib.parse.quote(version, safe="")
    release = github_json(API + "/repos/" + owner + "/" + repo_name + suffix, token)
    if not isinstance(release, dict):
        raise vr.ValidationError("release is not an object")
    if release.get("draft") or release.get("prerelease"):
        raise vr.ValidationError("latest release is draft or prerelease")
    tag = release.get("tag_name", "")
    match = vr.TAG_RE.match(tag) if isinstance(tag, str) else None
    if not match:
        raise vr.ValidationError("release tag must be vMAJOR.MINOR.PATCH")
    release_version = match.group(1)
    if version is not None and release_version != version:
        raise vr.ValidationError("release tag does not match the requested version")
    raw_published = release.get("published_at")
    if not isinstance(raw_published, str):
        raise vr.ValidationError("release published_at is missing")
    try:
        published = datetime.strptime(raw_published, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        try:
            published = datetime.fromisoformat(raw_published.replace("Z", "+00:00")).astimezone(timezone.utc)
        except ValueError:
            raise vr.ValidationError("release published_at is invalid")
    published_at = published.strftime("%Y-%m-%dT%H:%M:%SZ")
    return tag, release_version, published_at


def fetch_release_contents(owner, repo_name, tag, version, expected_name, token, require_name=True):
    base = RAW + "/" + owner + "/" + repo_name + "/" + urllib.parse.quote(tag, safe="") + "/"
    try:
        manifest_bytes = request_bytes(base + "plugin.json", "", "application/octet-stream", vr.MAX_MANIFEST_BYTES)
        source_bytes = request_bytes(base + "plugin.cs", "", "application/octet-stream", vr.MAX_SOURCE_BYTES)
    except NotFound as exc:
        raise vr.ValidationError("release is missing plugin.json or plugin.cs: " + str(exc))
    label = expected_name or (owner + "/" + repo_name)
    manifest = vr.load_json_text(manifest_bytes.decode("utf-8-sig"), label + " plugin.json")
    vr.validate_manifest(manifest, label, expected_name=expected_name if require_name else None, expected_version=version)
    if not source_bytes:
        raise vr.ValidationError(label + ": plugin.cs is empty")
    try:
        source_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise vr.ValidationError(label + ": plugin.cs is not valid UTF-8")
    actual_hash = hashlib.sha256(source_bytes).hexdigest()
    if actual_hash != manifest["source_sha256"]:
        raise vr.ValidationError(label + ": plugin.cs SHA-256 does not match source_sha256")
    return manifest


def version_key(value):
    return tuple(int(part) for part in value.split("."))


def beijing_now_text():
    return datetime.now(timezone.utc).astimezone(BEIJING_TZ).strftime("%Y-%m-%d %H:%M:%S")


def format_beijing(utc_text):
    """Format a registry UTC timestamp as Beijing time for review output."""
    if not isinstance(utc_text, str) or not utc_text:
        return utc_text or ""
    try:
        parsed = datetime.strptime(utc_text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return utc_text
    return parsed.astimezone(BEIJING_TZ).strftime("%Y-%m-%d %H:%M")


def parse_added_at(value):
    """Accept Beijing time or UTC Z for --added-at and store UTC Z."""
    if not isinstance(value, str):
        raise vr.ValidationError("--added-at must be text")
    text = value.strip()
    if vr.ADDED_AT_RE.match(text):
        try:
            datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            pass
        else:
            return text
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            parsed = datetime.strptime(text, fmt).replace(tzinfo=BEIJING_TZ)
        except ValueError:
            continue
        return parsed.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    raise vr.ValidationError(
        "--added-at must be Beijing time 'YYYY-MM-DD HH:MM[:SS]' or UTC 'YYYY-MM-DDTHH:MM:SSZ'")


def approved_fields_match(entry, manifest, published_at):
    icon_matches = "icon" not in manifest or entry["icon"] == manifest["icon"]
    return (entry["name"] == manifest["name"]
            and entry["id"] == manifest["id"]
            and entry["version"] == manifest["version"]
            and entry["author"] == manifest["author"]
            and entry["description"] == manifest["description"]
            and entry["license"] == manifest["license"]
            and entry["min_host_version"] == manifest["min_host_version"]
            and entry["source_sha256"] == manifest["source_sha256"]
            and entry["published_at"] == published_at
            and icon_matches)


def apply_manifest(entry, manifest, published_at):
    entry["name"] = manifest["name"]
    entry["id"] = manifest["id"]
    entry["version"] = manifest["version"]
    entry["author"] = manifest["author"]
    entry["description"] = manifest["description"]
    entry["license"] = manifest["license"]
    entry["min_host_version"] = manifest["min_host_version"]
    entry["source_sha256"] = manifest["source_sha256"]
    entry["published_at"] = published_at
    if "icon" in manifest:
        entry["icon"] = manifest["icon"]


def find_name_conflict(registry, name, exclude_repo=None):
    key = vr.name_key(name)
    excluded = exclude_repo.casefold() if exclude_repo else None
    for item in registry["plugins"]:
        if excluded is not None and item["repo"].casefold() == excluded:
            continue
        if vr.name_key(item["name"]) == key:
            return item
    return None


def read_registry():
    text = vr.REGISTRY.read_text(encoding="utf-8-sig")
    registry = vr.load_json_text(text, "plugins.json")
    vr.validate_registry(registry)
    return registry


def save_registry(registry):
    vr.validate_registry(registry)
    text = vr.dump_registry(registry)
    old = vr.REGISTRY.read_text(encoding="utf-8-sig") if vr.REGISTRY.is_file() else ""
    changed = text != old
    if changed:
        vr.REGISTRY.write_text(text, encoding="utf-8")
    return changed


def build_report(pending, warnings, generated_at=None):
    lines = []
    if (pending or warnings) and generated_at:
        lines.extend([
            "> 同步运行时间：" + generated_at + "（北京时间，UTC+8）",
            "> 下列发布时间与审查时间均按北京时间展示；`plugins.json` 中仍按 UTC（`Z`）存储，以兼容客户端。",
            "",
        ])
    if pending:
        lines.extend([
            "## 待审查的插件版本更新",
            "",
            "> 自动同步只更新 Star 等非版本信息。下面这些新版本尚未写入 `plugins.json`，客户端仍只分发当前已审核版本。",
            "",
            "| 插件 | 仓库 | 已审核版本 | 待审查版本 | 名称变更 | 发布时间（北京时间） | 源码 SHA-256 |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ])
        for item in pending:
            name_change = "—"
            if item["candidate_name"] != item["name"]:
                name_change = item["name"] + " → " + item["candidate_name"]
            lines.append("| %s | `%s` | %s | %s | %s | %s | `%s` |" % (
                item["name"], item["repo"], item["approved"], item["candidate"],
                name_change, format_beijing(item["published_at"]), item["source_sha256"]))
        lines.extend([
            "",
            "### 审查与发布",
            "",
            "1. 逐项审查上表仓库的新版本：`plugin.cs`、`plugin.json`、Release 说明、权限与网络/写入行为；确认版本号与 tag 一致、没有未说明的行为变化。",
            "2. 审查通过后，在 Actions 中手动运行 **approve-plugin** 工作流：`repository` 填 `owner/repo`，`version` 填待审查版本号。该工作流只接受手动触发，会重新校验清单、源码哈希和图标，并把审核版本写入 `plugins.json`。",
            "3. 不要直接手改版本字段；未通过审查的版本保持不发布。审查被拒绝时无需操作，客户端继续分发原版本。",
            "",
        ])
    if warnings:
        lines.extend(["## 同步提示", ""])
        for warning in warnings:
            lines.append("- " + warning)
        lines.append("")
    return "\n".join(lines).strip() + ("\n" if lines else "")


def run_sync(token, report_path):
    generated_at = beijing_now_text()
    registry = read_registry()
    entries = registry["plugins"]
    pending = []
    warnings = []
    star_changes = 0
    for entry in entries:
        match = vr.GITHUB_REPO_RE.match(entry["repo"])
        if not match:
            warnings.append(entry["name"] + ": 仓库地址无效，已跳过")
            continue
        owner, repo_name = match.group(1), match.group(2)
        label = entry["name"] + " (" + owner + "/" + repo_name + ")"
        try:
            stars = fetch_repo_meta(owner, repo_name, token)
            if entry["stars"] != stars:
                log("stars %s: %d -> %d" % (label, entry["stars"], stars))
                entry["stars"] = stars
                star_changes += 1
        except Exception as exc:
            warnings.append(label + ": 读取仓库信息失败，保留原数据（" + str(exc) + "）")
            continue
        try:
            tag, latest_version, latest_published = fetch_release(owner, repo_name, token)
        except NotFound:
            warnings.append(label + ": 没有正式 Release，保留已审核版本 " + entry["version"])
            continue
        except Exception as exc:
            warnings.append(label + ": 读取最新 Release 失败，保留已审核版本 " + entry["version"] + "（" + str(exc) + "）")
            continue
        approved_version = entry["version"]
        relation = "newer" if version_key(latest_version) > version_key(approved_version) else ("same" if latest_version == approved_version else "older")
        if relation == "older":
            warnings.append(label + ": 最新正式版 " + latest_version + " 低于已审核版本 " + approved_version + "，保留已审核版本")
            continue
        try:
            manifest = fetch_release_contents(owner, repo_name, tag, latest_version, entry["name"], None, require_name=False)
        except Exception as exc:
            warnings.append(label + ": 版本 " + latest_version + " 校验失败，未登记审查（" + str(exc) + "）")
            continue
        if relation == "same":
            if not approved_fields_match(entry, manifest, latest_published):
                warnings.append(label + ": 已审核版本 " + approved_version + " 的 tag 内容与名单记录不一致，保留原审核记录")
            continue
        if "icon" not in manifest:
            warnings.append(label + ": 新版本 " + latest_version + " 的 plugin.json 缺少 icon，无法登记审批；请作者补充后再发布")
            continue
        conflict = find_name_conflict(registry, manifest["name"], exclude_repo=entry["repo"])
        if conflict is not None:
            warnings.append(label + ": 新版本 " + latest_version + " 的名称「" + manifest["name"]
                            + "」与已上架插件「" + conflict["name"] + "」（" + conflict["repo"] + "）重名，无法登记审批")
            continue
        pending.append({
            "name": entry["name"],
            "candidate_name": manifest["name"],
            "repo": owner + "/" + repo_name,
            "approved": approved_version,
            "candidate": latest_version,
            "published_at": latest_published,
            "source_sha256": manifest["source_sha256"],
        })
        if manifest["name"] != entry["name"]:
            log("pending review %s: %s -> %s (rename %s -> %s, 发布 %s 北京时间)" % (
                label, approved_version, latest_version, entry["name"], manifest["name"],
                format_beijing(latest_published)))
        else:
            log("pending review %s: %s -> %s (发布 %s 北京时间)" % (
                label, approved_version, latest_version, format_beijing(latest_published)))
    report = build_report(pending, warnings, generated_at)
    if report_path:
        Path(report_path).write_text(report, encoding="utf-8")
    elif report:
        log("\n" + report)
    changed = save_registry(registry)
    log("sync summary (%s 北京时间): stars updated=%d, pending review=%d, warnings=%d, registry changed=%s" % (
        generated_at, star_changes, len(pending), len(warnings), str(changed).lower()))
    for warning in warnings:
        log("WARN: " + warning)
    return 0


def run_add(full_name, name, version, added_at, token):
    if not FULL_NAME_RE.match(full_name or ""):
        raise vr.ValidationError("--add must be owner/capslocklite-plugin-<slug>")
    if not isinstance(name, str) or not (1 <= len(name) <= 60) or any(ch in name for ch in "\r\n\t") or name != name.strip():
        raise vr.ValidationError("--name must be 1-60 trimmed single-line characters")
    if version and not vr.VERSION_RE.match(version):
        raise vr.ValidationError("--version must be MAJOR.MINOR.PATCH")
    if added_at is None:
        added_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    added_at = parse_added_at(added_at)
    registry = read_registry()
    owner, repo_name = FULL_NAME_RE.match(full_name).groups()
    explicit_repo = "https://github.com/" + owner + "/" + repo_name
    for item in registry["plugins"]:
        if item["repo"].casefold() == explicit_repo.casefold():
            raise vr.ValidationError(full_name + " is already listed; use --approve for a new version")
        if vr.name_key(item["name"]) == vr.name_key(name):
            raise vr.ValidationError("plugin name is already listed: %s (%s, %s)" % (
                item["name"], item["repo"], item["id"]))
    stars = fetch_repo_meta(owner, repo_name, token)
    tag, release_version, published_at = fetch_release(owner, repo_name, token, version)
    manifest = fetch_release_contents(owner, repo_name, tag, release_version, name, None)
    if "icon" not in manifest:
        raise vr.ValidationError("plugin.json must contain an icon before adding the plugin")
    for item in registry["plugins"]:
        if item["id"].casefold() == manifest["id"].casefold():
            raise vr.ValidationError("plugin id is already listed: " + manifest["id"])
    entry = {
        "name": name,
        "repo": explicit_repo,
        "added_at": added_at,
        "icon": manifest["icon"],
        "stars": stars,
        "id": manifest["id"],
        "version": manifest["version"],
        "author": manifest["author"],
        "description": manifest["description"],
        "license": manifest["license"],
        "min_host_version": manifest["min_host_version"],
        "source_sha256": manifest["source_sha256"],
        "published_at": published_at,
    }
    registry["plugins"].append(entry)
    changed = save_registry(registry)
    log("added: %s %s (%s, source %s) registry changed=%s" % (
        full_name, release_version, name, manifest["source_sha256"][:12], str(changed).lower()))
    return 0


def run_approve(full_name, version, token):
    if not FULL_NAME_RE.match(full_name or ""):
        raise vr.ValidationError("--approve must be owner/capslocklite-plugin-<slug>")
    if not isinstance(version, str) or not vr.VERSION_RE.match(version):
        raise vr.ValidationError("--version must be MAJOR.MINOR.PATCH")
    registry = read_registry()
    entry = None
    for item in registry["plugins"]:
        listed = item["repo"].replace("https://github.com/", "", 1)
        if listed.casefold() == full_name.casefold():
            entry = item
            break
    if entry is None:
        raise vr.ValidationError(full_name + " is not listed in plugins.json")
    match = vr.GITHUB_REPO_RE.match(entry["repo"])
    if not match:
        raise vr.ValidationError(entry["repo"] + ": invalid repository URL")
    owner, repo_name = match.group(1), match.group(2)
    if (owner + "/" + repo_name).casefold() != full_name.casefold():
        raise vr.ValidationError("requested repository does not match the listed repository")
    current_version = entry["version"]
    if version_key(version) < version_key(current_version):
        raise vr.ValidationError("cannot downgrade approved version %s to %s" % (current_version, version))
    stars = fetch_repo_meta(owner, repo_name, token)
    tag, release_version, published_at = fetch_release(owner, repo_name, token, version)
    manifest = fetch_release_contents(owner, repo_name, tag, release_version, entry["name"], token, require_name=False)
    if version == current_version:
        if not approved_fields_match(entry, manifest, published_at):
            raise vr.ValidationError("version %s is already approved with different content; publish a new version" % version)
        log("already approved: %s %s" % (full_name, version))
    else:
        if "icon" not in manifest:
            raise vr.ValidationError("version %s plugin.json must contain an icon before approval" % version)
        conflict = find_name_conflict(registry, manifest["name"], exclude_repo=entry["repo"])
        if conflict is not None:
            raise vr.ValidationError("plugin name is already listed: %s (%s, %s)" % (
                conflict["name"], conflict["repo"], conflict["id"]))
        old_name = entry["name"]
        apply_manifest(entry, manifest, published_at)
        if old_name != manifest["name"]:
            log("renamed: %s -> %s" % (old_name, manifest["name"]))
        log("approved: %s %s -> %s (source %s, 发布 %s 北京时间)" % (
            full_name, current_version, version, manifest["source_sha256"][:12],
            format_beijing(published_at)))
    entry["stars"] = stars
    changed = save_registry(registry)
    log("registry changed=" + str(changed).lower())
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync", action="store_true", help="crawl listed repositories; stars update, new versions are report-only")
    parser.add_argument("--approve", metavar="OWNER/REPO", help="approve one listed repository version")
    parser.add_argument("--add", metavar="OWNER/REPO", help="add a new listed repository from its reviewed plugin.json")
    parser.add_argument("--name", help="display name for --add; must match plugin.json")
    parser.add_argument("--added-at", help="listing time for --add: Beijing 'YYYY-MM-DD HH:MM[:SS]' or UTC 'YYYY-MM-DDTHH:MM:SSZ' (defaults to now; stored as UTC Z)")
    parser.add_argument("--version", help="version to approve/add (defaults to latest formal Release)")
    parser.add_argument("--report", help="write pending-review Markdown report to this path")
    parser.add_argument("--token", default=token_from_env(), help="GitHub token (defaults to GITHUB_TOKEN/GH_TOKEN)")
    args = parser.parse_args()
    try:
        modes = int(args.sync) + int(bool(args.approve)) + int(bool(args.add))
        if modes > 1:
            raise vr.ValidationError("use only one of --sync, --add or --approve")
        if args.add:
            if not args.name:
                raise vr.ValidationError("--name is required with --add")
            return run_add(args.add, args.name, args.version, args.added_at, args.token)
        if args.approve:
            if not args.version:
                raise vr.ValidationError("--version is required with --approve")
            return run_approve(args.approve, args.version, args.token)
        if args.sync:
            return run_sync(args.token, args.report)
        parser.print_help()
        return 2
    except vr.ValidationError as exc:
        log("ERROR: " + str(exc))
        return 1


if __name__ == "__main__":
    sys.exit(main())
