"""Validate Home Assistant blueprints in blueprints/**.

Usage: python scripts/validate_blueprints.py [repo_root]
Prints one "<path>: <message>" line per problem and exits non-zero if any.
"""

import sys
from pathlib import Path

import yaml

SOURCE_URL_BASE = "https://github.com/sirmeili/meiBlueprints/blob/main/"
DOMAINS = ("automation", "script", "template")


class InputRef(str):
    """The key named by a `!input` tag."""


class BlueprintLoader(yaml.SafeLoader):
    pass


BlueprintLoader.add_constructor(
    "!input", lambda loader, node: InputRef(loader.construct_scalar(node))
)


def validate_repo(root):
    root = Path(root)
    problems = []
    for path in sorted((root / "blueprints").rglob("*.yaml")):
        problems.extend(validate_file(root, path))
    return problems


def validate_file(root, path):
    rel = path.relative_to(root).as_posix()
    problems = []
    doc = path.with_suffix(".md")
    if not doc.is_file():
        problems.append(f"{rel}: missing doc {doc.relative_to(root).as_posix()}")
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=BlueprintLoader)
    except yaml.YAMLError as err:
        return problems + [f"{rel}: YAML does not parse: {err}".replace("\n", " ")]

    if not isinstance(data, dict) or not isinstance(data.get("blueprint"), dict):
        return problems + [f"{rel}: no blueprint: block at the top level"]

    meta = data["blueprint"]
    parts = path.relative_to(root / "blueprints").parts
    folder = parts[0] if len(parts) == 2 else None
    if folder not in DOMAINS:
        problems.append(
            f"{rel}: must be in blueprints/automation, blueprints/script or blueprints/template"
        )
    elif meta.get("domain") != folder:
        problems.append(
            f"{rel}: blueprint.domain is '{meta.get('domain')}' but the folder expects '{folder}'"
        )
    expected_url = SOURCE_URL_BASE + rel
    if meta.get("source_url") != expected_url:
        problems.append(f"{rel}: blueprint.source_url must be {expected_url}")
    if not (meta.get("homeassistant") or {}).get("min_version"):
        problems.append(f"{rel}: blueprint.homeassistant.min_version is missing")

    declared = declared_inputs(meta.get("input") or {})
    body = {key: value for key, value in data.items() if key != "blueprint"}
    for ref in sorted(input_refs(body) - declared.keys()):
        problems.append(f"{rel}: !input {ref} is not a declared input")
    for key, definition in declared.items():
        if "entity" not in (definition.get("selector") or {}) and "default" not in definition:
            problems.append(f"{rel}: input {key} has no default")
    return problems


def declared_inputs(inputs):
    """Map each input key to its definition, flattening sections."""
    found = {}
    for key, value in inputs.items():
        if isinstance(value, dict) and "input" in value:
            found.update(declared_inputs(value["input"] or {}))
        else:
            found[key] = value or {}
    return found


def input_refs(node):
    if isinstance(node, InputRef):
        return {str(node)}
    if isinstance(node, dict):
        return set().union(*(input_refs(v) for v in node.values()))
    if isinstance(node, list):
        return set().union(*(input_refs(v) for v in node))
    return set()


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(__file__).resolve().parent.parent
    problems = validate_repo(root)
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
