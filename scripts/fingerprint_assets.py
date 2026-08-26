#!/usr/bin/env python3

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


HASH_LENGTH = 12
TEXT_SUFFIXES = {".css", ".html", ".js", ".json", ".txt", ".xml"}

LEAF_ASSETS = (
    "assets/img/brand/spearlink-wordmark.png",
    "assets/img/favicons/apple-touch-icon.png",
    "assets/img/favicons/favicon-16x16.png",
    "assets/img/favicons/favicon-32x32.png",
    "assets/img/social/spearlink-share.png",
)

CODE_ASSETS = (
    "assets/css/site.css",
    "assets/js/analytics.js",
    "assets/js/site.js",
)


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:HASH_LENGTH]


def fingerprinted_path(path: Path) -> Path:
    return path.with_name(f"{path.stem}.{fingerprint(path)}{path.suffix}")


def rename_assets(root: Path, relative_paths: tuple[str, ...]) -> dict[str, str]:
    replacements: dict[str, str] = {}
    for relative_path in relative_paths:
        source = root / relative_path
        if not source.is_file():
            raise FileNotFoundError(f"asset does not exist: {relative_path}")
        if source.is_symlink():
            raise ValueError(f"asset must not be a symbolic link: {relative_path}")

        destination = fingerprinted_path(source)
        if destination.exists():
            raise FileExistsError(
                f"fingerprinted destination already exists: {destination.relative_to(root)}"
            )
        source.rename(destination)
        replacements[relative_path] = destination.relative_to(root).as_posix()
    return replacements


def rewrite_references(root: Path, replacements: dict[str, str]) -> int:
    updated_files = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue

        original = path.read_text(encoding="utf-8", errors="strict")
        updated = original
        for old_path, new_path in replacements.items():
            updated = updated.replace(old_path, new_path)

        if updated != original:
            path.write_text(updated, encoding="utf-8")
            updated_files += 1
    return updated_files


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Fingerprint mutable assets in a generated static artifact."
    )
    parser.add_argument("root")
    arguments = parser.parse_args()

    root = Path(arguments.root).resolve()
    if not root.is_dir():
        parser.error(f"artifact directory does not exist: {root}")

    replacements = rename_assets(root, LEAF_ASSETS)
    updated_files = rewrite_references(root, replacements)

    code_replacements = rename_assets(root, CODE_ASSETS)
    replacements.update(code_replacements)
    updated_files += rewrite_references(root, code_replacements)

    print(
        f"Fingerprinting prepared {len(replacements)} assets "
        f"and updated {updated_files} files"
    )
    for source, destination in replacements.items():
        print(f"- {source} -> {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
