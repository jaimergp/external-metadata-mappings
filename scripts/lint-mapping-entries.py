import json
import sys
from functools import cache
from pathlib import Path
from urllib.request import urlretrieve

#: The registry lives in its own repository. This hook needs network access to fetch it.
REGISTRY_URL = (
    "https://raw.githubusercontent.com/jaimergp/external-metadata-registry/main/"
    "data/v2/registry.json"
)


def _as_list(value: str | list[str] | None) -> list[str]:
    if not value:
        return []
    if isinstance(value, str):
        return [value]
    return value


@cache
def canonical_ids() -> set[str]:
    """
    Canonical IDs are those that do not implement any pkg: PURL (pkg:virtual/ are ok).
    """
    path, _ = urlretrieve(REGISTRY_URL)
    registry = json.loads(Path(path).read_text())
    return {
        purl
        for purl, definition in registry["definitions"].items()
        if all(
            provided.startswith("pkg:virtual/")
            for provided in _as_list(definition.get("provides"))
        )
    }


exit_code = 0

for path in sorted(sys.argv[1:]):
    CANONICAL_IDs = canonical_ids()
    with open(path) as f:
        data = json.load(f)
        mapping_ids = {item["id"] for item in data["mappings"]}
        specs_from_ids = {
            item["specs_from"] for item in data["mappings"] if item.get("specs_from")
        }
        if missing := CANONICAL_IDs.difference(mapping_ids):
            print(f"Some canonical IDs are missing in mapping '{path}':")
            for item in sorted(missing):
                print("-", item)
            exit_code = 1
        if extra := mapping_ids.difference(CANONICAL_IDs):
            print(f"Some IDs in mapping '{path}' are not recognized as canonical:")
            for item in sorted(extra):
                print("-", item)
            exit_code = 1
        if missing_from := specs_from_ids.difference(mapping_ids):
            print(
                f"Some IDs used as 'specs_from' values in '{path}' are not defined in this mapping:"
            )
            for item in sorted(missing_from):
                print("-", item)
            exit_code = 1
        for package_manager in data.get("package_managers", ()):
            for command_name, command_details in package_manager.get(
                "commands", {}
            ).items():
                if (command_args := command_details.get("command")) and not any(
                    "{}" in arg for arg in command_args
                ):
                    print(
                        f"{path}: package_managers.{package_manager['name']}.commands.{command_name}.command",
                        "is missing the placeholder '{}'",
                    )
                    exit_code = 1
            if specifier_syntax := package_manager.get("specifier_syntax", {}):
                if "{name}" not in specifier_syntax["name_only"]:
                    print(
                        f"{path}: package_managers.{package_manager['name']}.specifier_syntax.name_only",
                        "does not include the '{name}' placeholder.",
                    )
                    exit_code = 1
                exact_version = specifier_syntax["exact_version"]
                if exact_version and not any("{name}" in arg for arg in exact_version):
                    print(
                        f"{path}: package_managers.{package_manager['name']}.specifier_syntax.exact_version",
                        "does not have any fields with the '{name}' placeholder.",
                    )
                    exit_code = 1
                if exact_version and not any(
                    "{version}" in arg for arg in exact_version or ()
                ):
                    print(
                        f"{path}: package_managers.{package_manager['name']}.specifier_syntax.exact_version",
                        "does not have any fields with the '{version}' placeholder.",
                    )
                    exit_code = 1
                if version_ranges := specifier_syntax.get("version_ranges"):
                    if not any("{ranges}" in arg for arg in version_ranges["syntax"]):
                        print(
                            f"{path}: package_managers.{package_manager['name']}.specifier_syntax.version_ranges.syntax",
                            "does not have any fields with the '{ranges}' placeholder.",
                        )
                        exit_code = 1
                    for opkey in (
                        "equal",
                        "greater_than",
                        "greater_than_equal",
                        "less_than",
                        "less_than_equal",
                    ):
                        op = version_ranges[opkey]
                        if op is None:
                            continue
                        if "{version}" not in op:
                            print(
                                f"{path}: package_managers.{package_manager['name']}.specifier_syntax.version_ranges.{opkey}",
                                "does not have a '{version}' placeholder.",
                            )
                            exit_code = 1


sys.exit(exit_code)
