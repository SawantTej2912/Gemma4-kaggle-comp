#!/usr/bin/env python3
"""Verify the offline dependency bundle without installing its wheels."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from email.parser import Parser
from pathlib import Path

TARGET_PYTHON = (3, 13)
TARGET_INTERPRETER = "cp313"
TARGET_ABIS = ("cp313", "abi3", "none")
TARGET_PLATFORMS = ("manylinux_2_17_x86_64", "manylinux2014_x86_64")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def metadata(path: Path):
    with zipfile.ZipFile(path) as archive:
        names = [name for name in archive.namelist() if name.endswith(".dist-info/METADATA")]
        if len(names) != 1:
            raise ValueError(f"{path.name}: expected one METADATA file, found {len(names)}")
        return Parser().parsestr(archive.read(names[0]).decode("utf-8"))


def bootstrap_name(name: str) -> str:
    """Canonicalize a project name without importing the packaging project."""
    return re.sub(r"[-_.]+", "-", name).lower()


def bootstrap_packaging(manifest: dict, wheel_dir: Path) -> Path:
    """Integrity-check and load the bundled packaging wheel in isolation."""
    matches = [
        item for item in manifest["packages"]
        if bootstrap_name(item["name"]) == "packaging"
    ]
    if len(matches) != 1:
        raise SystemExit("Manifest must contain exactly one packaging entry")

    item = matches[0]
    wheel_name = item["wheel"]
    if Path(wheel_name).name != wheel_name:
        raise SystemExit("The packaging wheel filename must not contain a path")
    wheel = wheel_dir / wheel_name
    if not wheel.is_file():
        raise SystemExit(f"The pinned packaging wheel is missing: {wheel}")

    expected_digest = item.get("sha256")
    if not expected_digest:
        raise SystemExit("The packaging bootstrap wheel requires a pinned SHA-256 digest")
    digest = sha256(wheel)
    if digest != expected_digest:
        raise SystemExit(f"{wheel.name}: bootstrap SHA-256 mismatch: {digest}")

    try:
        meta = metadata(wheel)
        with zipfile.ZipFile(wheel) as archive:
            if "packaging/__init__.py" not in archive.namelist():
                raise SystemExit(f"{wheel.name}: packaging/__init__.py is missing")
    except (OSError, UnicodeError, zipfile.BadZipFile, ValueError) as exc:
        raise SystemExit(f"Cannot bootstrap from {wheel.name}: {exc}") from exc

    if bootstrap_name(meta.get("Name", "")) != "packaging":
        raise SystemExit(f"{wheel.name}: METADATA project name is not packaging")
    if meta.get("Version") != item["version"]:
        raise SystemExit(f"{wheel.name}: METADATA version does not match the manifest")

    # Python can import a pure-Python wheel directly as a zip archive. This
    # affects only this verifier process and never installs anything globally.
    sys.path.insert(0, str(wheel.resolve()))
    return wheel


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--wheel-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if sys.version_info[:2] != (3, 13):
        raise SystemExit(f"CPython 3.13 is required; found {sys.version}")

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    bootstrap_packaging(manifest, args.wheel_dir)

    from packaging.markers import default_environment
    from packaging.requirements import Requirement
    from packaging.specifiers import SpecifierSet
    from packaging.tags import compatible_tags, cpython_tags
    from packaging.utils import canonicalize_name, parse_wheel_filename
    from packaging.version import Version

    expected = {canonicalize_name(item["name"]): item for item in manifest["packages"]}
    target_tags = set(cpython_tags(python_version=TARGET_PYTHON,
            abis=TARGET_ABIS,
            platforms=TARGET_PLATFORMS,
        )
    )
    target_tags.update(compatible_tags(python_version=TARGET_PYTHON,
            interpreter=TARGET_INTERPRETER,
            platforms=TARGET_PLATFORMS,
        )
    )
    found = {}
    inventory = []

    for path in sorted(args.wheel_dir.glob("*.whl")):
        name, version, _build, tags = parse_wheel_filename(path.name)
        canonical = canonicalize_name(name)
        if canonical not in expected:
            raise SystemExit(f"Unexpected wheel in bundle: {path.name}")
        if canonical in found:
            raise SystemExit(f"Duplicate wheel for {canonical}: {found[canonical].name}, {path.name}")
        if not tags.intersection(target_tags):
            raise SystemExit(f"Wheel is incompatible with Kaggle CPython 3.13/Linux x86-64: {path.name}"
            )

        item = expected[canonical]
        if version != Version(item["version"]):
            raise SystemExit(f"{path.name}: expected {canonical} {item['version']}, found {version}")
        if path.name != item["wheel"]:
            raise SystemExit(f"{canonical}: expected filename {item['wheel']}, found {path.name}")

        digest = sha256(path)
        if item.get("sha256") and digest != item["sha256"]:
            raise SystemExit(f"{path.name}: SHA-256 mismatch: {digest}")

        meta = metadata(path)
        if canonicalize_name(meta["Name"]) != canonical or Version(meta["Version"]) != version:
            raise SystemExit(f"{path.name}: filename and METADATA disagree")
        requires_python = meta.get("Requires-Python")
        if requires_python and Version("3.13") not in SpecifierSet(requires_python):
            raise SystemExit(f"{path.name}: Requires-Python {requires_python!r} excludes CPython 3.13"
            )
        found[canonical] = path
        inventory.append({
            "name": canonical,
            "version": str(version),
            "wheel": path.name,
            "sha256": digest,
            "requires_python": requires_python,
            "requires_dist": meta.get_all("Requires-Dist", []),
        })

    missing = sorted(set(expected) - set(found))
    if missing:
        raise SystemExit(f"Bundle is incomplete; missing wheels: {missing}")

    environment = default_environment()
    environment["python_version"] = "3.13"
    environment["python_full_version"] = ".".join(map(str, sys.version_info[:3]))
    environment["implementation_name"] = "cpython"
    environment["platform_python_implementation"] = "CPython"
    environment["os_name"] = "posix"
    environment["sys_platform"] = "linux"
    environment["platform_system"] = "Linux"
    environment["platform_machine"] = "x86_64"
    environment["extra"] = ""
    versions = {item["name"]: Version(item["version"]) for item in inventory}
    for item in inventory:
        for raw in item["requires_dist"]:
            requirement = Requirement(raw)
            if requirement.marker and not requirement.marker.evaluate(environment):
                continue
            dependency = canonicalize_name(requirement.name)
            if dependency not in versions:
                raise SystemExit(f"{item['name']} requires missing dependency {raw}")
            if requirement.specifier and versions[dependency] not in requirement.specifier:
                raise SystemExit(f"{item['name']} requires {raw}, but bundle has {versions[dependency]}"
                )

    output = {
        "complete": True,
        "verification_python": sys.version,
        "target": {
            "python": "CPython 3.13",
            "implementation": "cp",
            "abis": list(TARGET_ABIS),
            "platforms": list(TARGET_PLATFORMS),
        },
        "wheel_count": len(inventory),
        "wheels": inventory,
    }
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
