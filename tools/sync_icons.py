#!/usr/bin/env python3
"""Bundle icons/<slug>.json sources into plugins.json, or check they are in sync."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_registry import ValidationError, dump_registry, load_json_text, validate_icon  # noqa: E402


def main():
    check = "--check" in sys.argv[1:]
    registry_path = ROOT / "plugins.json"
    registry = load_json_text(registry_path.read_text(encoding="utf-8-sig"), "plugins.json")
    if not isinstance(registry, dict) or set(registry.keys()) != {"schema_version", "plugins"}:
        raise ValidationError("plugins.json: only schema_version and plugins are allowed")
    if type(registry.get("schema_version")) is not int or registry["schema_version"] != 2:
        raise ValidationError("plugins.json: schema_version must be 2")
    plugins = registry.get("plugins")
    if not isinstance(plugins, list):
        raise ValidationError("plugins.json: plugins must be an array")
    changed = 0
    for index, item in enumerate(plugins):
        label = "plugins[%d]" % index
        if not isinstance(item, dict) or not isinstance(item.get("repo"), str):
            raise ValidationError(label + ": missing repo")
        repo_name = item["repo"].rstrip("/").rsplit("/", 1)[-1]
        if not repo_name.startswith("capslocklite-plugin-"):
            raise ValidationError(label + ": repo must be capslocklite-plugin-<slug>")
        slug = repo_name[len("capslocklite-plugin-"):]
        icon_path = ROOT / "icons" / (slug + ".json")
        if not icon_path.is_file():
            raise ValidationError(label + ": missing icons/%s.json" % slug)
        icon = load_json_text(icon_path.read_text(encoding="utf-8-sig"), "icons/%s.json" % slug)
        validate_icon(icon, "icons/%s.json" % slug)
        if item.get("icon") != icon:
            changed += 1
            if check:
                raise ValidationError(label + ": embedded icon is out of sync with icons/%s.json" % slug)
            item["icon"] = icon
    if check:
        print("icons in sync (%d plugins)" % len(plugins))
        return 0
    registry_path.write_text(dump_registry(registry), encoding="utf-8")
    print("embedded %d icon source(s) into plugins.json (%d plugins)" % (changed, len(plugins)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ValidationError as exc:
        print("ERROR: " + str(exc))
        sys.exit(1)
