#!/usr/bin/env python3

from __future__ import annotations

import argparse
import re
from pathlib import Path


ATTRIBUTE_URL = re.compile(
    r'(?P<prefix>\b(?:href|src|action|poster)=["\'])(?P<url>/(?!/)[^"\']*)',
    flags=re.IGNORECASE,
)
META_REFRESH_URL = re.compile(
    r'(?P<prefix>\bcontent=["\'][^"\']*?\burl=)(?P<url>/(?!/)[^"\']*)',
    flags=re.IGNORECASE,
)
LOCATION_URL = re.compile(
    r'(?P<prefix>\b(?:window\.)?location\.(?:replace|assign)\(\s*["\'])(?P<url>/(?!/)[^"\']*)',
    flags=re.IGNORECASE,
)


def normalise_base_path(raw_base_path: str) -> str:
    base_path = raw_base_path.strip()
    if base_path in {"", "/"}:
        return ""
    if not base_path.startswith("/"):
        raise ValueError("base path must be empty or begin with /")

    base_path = base_path.rstrip("/")
    segments = base_path.lstrip("/").split("/")
    if any(segment in {"", ".", ".."} for segment in segments):
        raise ValueError("base path contains an unsafe segment")
    if any(not re.fullmatch(r"[A-Za-z0-9._~-]+", segment) for segment in segments):
        raise ValueError("base path contains unsupported characters")
    return base_path


def add_base_path(match: re.Match[str], base_path: str) -> str:
    return f"{match.group('prefix')}{base_path}{match.group('url')}"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Prefix root-relative links in a static Pages artifact."
    )
    parser.add_argument("root")
    parser.add_argument("base_path", nargs="?", default="")
    arguments = parser.parse_args()

    root = Path(arguments.root).resolve()
    if not root.is_dir():
        parser.error(f"artifact directory does not exist: {root}")

    try:
        base_path = normalise_base_path(arguments.base_path)
    except ValueError as error:
        parser.error(str(error))

    if not base_path:
        print("Prepared artifact for the site root")
        return 0

    replacements = 0
    for page in sorted(root.rglob("*.html")):
        original = page.read_text(encoding="utf-8", errors="strict")
        updated = original
        for pattern in (ATTRIBUTE_URL, META_REFRESH_URL, LOCATION_URL):
            updated, count = pattern.subn(
                lambda match: add_base_path(match, base_path),
                updated,
            )
            replacements += count
        if updated != original:
            page.write_text(updated, encoding="utf-8")

    print(f"Prepared artifact for base path {base_path} ({replacements} links updated)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
