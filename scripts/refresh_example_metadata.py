#!/usr/bin/env python3
"""Refresh the synthetic bundle's binding schema and manifest hashes.

This intentionally preserves the checked-in Parquet fixtures so a specification
version bump does not create encoder-dependent binary churn.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
BUNDLE_ROOT = REPO_ROOT / "examples" / "synthetic.genome"
SCHEMA_VERSION = "1.1.0"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_dir(path: Path) -> str:
    digest = hashlib.sha256()
    for child in sorted(path.rglob("*")):
        if child.is_file():
            digest.update(child.relative_to(path).as_posix().encode())
            digest.update(b"\0")
            with child.open("rb") as handle:
                while chunk := handle.read(1024 * 1024):
                    digest.update(chunk)
    return digest.hexdigest()


def byte_size(path: Path) -> int:
    if path.is_dir():
        return sum(child.stat().st_size for child in path.rglob("*") if child.is_file())
    return path.stat().st_size


def main() -> None:
    shutil.copyfile(REPO_ROOT / "schema.json", BUNDLE_ROOT / "schema.json")

    manifest_path = BUNDLE_ROOT / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    previous_files = manifest.get("files") or {}
    manifest["schema_version"] = SCHEMA_VERSION
    manifest["pipeline_version"] = "synthetic-bundle-generator-1.1.0"
    manifest["files"] = {}

    for path in sorted(BUNDLE_ROOT.iterdir()):
        if path.name == "manifest.json":
            continue
        previous = previous_files.get(path.name, {})
        manifest["files"][path.name] = {
            "sha256": sha256_dir(path) if path.is_dir() else sha256_file(path),
            "rows": previous.get("rows"),
            "bytes": byte_size(path),
        }

    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
