#!/usr/bin/env python3

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from apply_base_path import normalise_base_path


MAX_ARTIFACT_BYTES = 1024 * 1024 * 1024
SECRET_PATTERNS = (
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
)
FORBIDDEN_DASH_FORMS = (
    chr(0x2014),
    "&" + "mdash;",
    "&#" + "8212;",
    "&#x" + "2014;",
)
HASH_LENGTH = 12
FINGERPRINTED_ASSETS = (
    "assets/css/site.css",
    "assets/js/analytics.js",
    "assets/img/brand/spearlink-wordmark.png",
    "assets/img/favicons/apple-touch-icon.png",
    "assets/img/favicons/favicon-16x16.png",
    "assets/img/favicons/favicon-32x32.png",
    "assets/img/social/spearlink-share.png",
)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: set[str] = set()
        self.references: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id"):
            self.ids.add(str(values["id"]))
        attribute = "href" if tag in {"a", "link"} else "src" if tag in {"img", "script"} else None
        if attribute and values.get(attribute):
            self.references.append(str(values[attribute]))


def parse_page(path: Path) -> PageParser:
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8", errors="strict"))
    return parser


def target_for(root: Path, page: Path, reference: str, base_path: str) -> tuple[Path, str]:
    parsed = urlsplit(reference)
    target_path = unquote(parsed.path)
    if not target_path:
        target = page
    elif target_path.startswith("/"):
        if base_path:
            if target_path == base_path:
                target_path = "/"
            elif target_path.startswith(f"{base_path}/"):
                target_path = target_path[len(base_path) :]
            else:
                raise ValueError(f"root-relative reference escapes configured base path: {reference}")
        target = root / target_path.lstrip("/")
    else:
        target = page.parent / target_path
    if target_path.endswith("/"):
        target /= "index.html"
    return target.resolve(), unquote(parsed.fragment)


def find_fingerprinted_asset(root: Path, relative_path: str) -> tuple[Path | None, str | None]:
    original = Path(relative_path)
    pattern = re.compile(
        rf"^{re.escape(original.stem)}\.([0-9a-f]{{{HASH_LENGTH}}}){re.escape(original.suffix)}$"
    )
    matches: list[tuple[Path, str]] = []
    for candidate in (root / original.parent).glob(f"{original.stem}.*{original.suffix}"):
        match = pattern.fullmatch(candidate.name)
        if match:
            matches.append((candidate, match.group(1)))
    if len(matches) != 1:
        return None, None
    return matches[0]


def main() -> int:
    argument_parser = argparse.ArgumentParser(description="Validate the Spearlink static deployment artifact.")
    argument_parser.add_argument("root", nargs="?", default="_deploy")
    argument_parser.add_argument(
        "--base-path",
        default=os.environ.get("SPEARLINK_BASE_PATH", ""),
        help="GitHub Pages base path, for example /website",
    )
    argument_parser.add_argument(
        "--asset-mode",
        default=os.environ.get("SPEARLINK_ASSET_MODE", "fingerprinted"),
        choices=("fingerprinted", "stable"),
        help="Expected asset publishing mode.",
    )
    arguments = argument_parser.parse_args()
    root = Path(arguments.root).resolve()
    asset_mode = arguments.asset_mode
    errors: list[str] = []

    try:
        base_path = normalise_base_path(arguments.base_path)
    except ValueError as error:
        argument_parser.error(str(error))

    if not root.is_dir():
        argument_parser.error(f"artifact directory does not exist: {root}")

    artifact_bytes = 0
    for artifact_path in root.rglob("*"):
        if artifact_path.is_symlink():
            errors.append(f"symbolic link is not allowed: {artifact_path.relative_to(root)}")
        elif artifact_path.is_file():
            artifact_bytes += artifact_path.stat().st_size
    if artifact_bytes > MAX_ARTIFACT_BYTES:
        errors.append(
            f"artifact is unexpectedly large: {artifact_bytes} bytes exceeds {MAX_ARTIFACT_BYTES}"
        )

    required = (
        "index.html",
        "404.html",
        "CNAME",
        ".nojekyll",
        "robots.txt",
        "sitemap.xml",
        "google7c29251e92896b47.html",
        "assets/img/brand/spearlink-cover.png",
        "assets/img/brand/spearlink-profile.png",
        "articles/index.html",
        "articles/llm-security-part-1/index.html",
        "articles/llm-security-part-2/index.html",
        "articles/enterprise-edr-evasion/index.html",
        "articles/aws-attack-vectors/index.html",
        "articles/azure-attack-vectors/index.html",
        "articles/aws-cross-account-access/index.html",
        "articles/red-team-lab-setup/index.html",
        "about/index.html",
        "services/index.html",
        "contact/index.html",
        "hello-operator/index.html",
        "research/index.html",
        "research/cases/index.html",
        "research-insights/index.html",
        "coming-soon/index.html",
    )
    for relative_path in required:
        if not (root / relative_path).is_file():
            errors.append(f"missing required file: {relative_path}")

    case_catalog = json.loads(
        (Path(__file__).resolve().parent.parent / "content/cases/index.json").read_text(
            encoding="utf-8"
        )
    )
    expected_case_slugs = {entry["slug"] for entry in case_catalog}
    actual_case_slugs = {
        path.parent.name
        for path in (root / "research/cases").glob("*/index.html")
    }
    if actual_case_slugs != expected_case_slugs:
        errors.append(
            f"case pages differ from catalog: expected {sorted(expected_case_slugs)}, "
            f"got {sorted(actual_case_slugs)}"
        )
    sitemap = (root / "sitemap.xml").read_text(encoding="utf-8")
    for route in ("/hello-operator/", "/research/", "/research/cases/", *(
        f"/research/cases/{slug}/" for slug in sorted(expected_case_slugs)
    )):
        if f"<loc>https://spearlinkcyber.com.au{route}</loc>" not in sitemap:
            errors.append(f"sitemap.xml: missing {route}")

    published_assets: dict[str, str] = {}
    for relative_path in FINGERPRINTED_ASSETS:
        original = root / relative_path
        if asset_mode == "stable":
            if not original.is_file():
                errors.append(f"missing stable asset: {relative_path}")
            published_assets[relative_path] = relative_path
            continue

        if original.exists():
            errors.append(f"unfingerprinted asset remains: {relative_path}")
        candidate, name_hash = find_fingerprinted_asset(root, relative_path)
        if candidate is None or name_hash is None:
            errors.append(f"expected one fingerprinted asset for: {relative_path}")
            continue

        content_hash = hashlib.sha256(candidate.read_bytes()).hexdigest()[:HASH_LENGTH]
        if content_hash != name_hash:
            errors.append(
                f"fingerprint does not match content: {candidate.relative_to(root)}"
            )
        published_assets[relative_path] = candidate.relative_to(root).as_posix()

    pages = sorted(root.rglob("*.html"))
    parsed_pages = {page.resolve(): parse_page(page) for page in pages}
    for page, parsed_page in parsed_pages.items():
        relative_page = page.relative_to(root)
        for reference in parsed_page.references:
            if reference.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
                continue
            try:
                target, fragment = target_for(root, page, reference, base_path)
            except ValueError as error:
                errors.append(f"{relative_page}: {error}")
                continue
            if not target.exists():
                errors.append(f"{relative_page}: missing reference {reference}")
                continue
            if fragment and target.suffix == ".html":
                target_page = parsed_pages.get(target)
                if target_page and fragment not in target_page.ids:
                    errors.append(f"{relative_page}: missing fragment {reference}")

    expected_analytics_path = (
        f"{base_path}/"
        f"{published_assets.get('assets/js/analytics.js', 'assets/js/analytics.js')}"
    )
    expected_stylesheet_path = (
        f"{base_path}/"
        f"{published_assets.get('assets/css/site.css', 'assets/css/site.css')}"
    )
    analytics_pages = [
        root / "index.html",
        root / "404.html",
        root / "about/index.html",
        root / "hello-operator/index.html",
        root / "research/index.html",
        root / "research/cases/index.html",
        *sorted((root / "research/cases").glob("*/index.html")),
        *sorted((root / "articles").rglob("index.html")),
    ]
    for page in analytics_pages:
        if not page.is_file():
            continue
        page_content = page.read_text(encoding="utf-8")
        if expected_analytics_path not in page_content:
            errors.append(f"{page.relative_to(root)}: analytics loader missing")
        if expected_stylesheet_path not in page_content:
            errors.append(f"{page.relative_to(root)}: stylesheet missing")

    social_pages = [
        root / "index.html",
        root / "about/index.html",
        root / "hello-operator/index.html",
        root / "research/index.html",
        root / "research/cases/index.html",
        *sorted((root / "research/cases").glob("*/index.html")),
        *sorted((root / "articles").rglob("index.html")),
    ]
    social_asset = published_assets.get(
        "assets/img/social/spearlink-share.png",
        "assets/img/social/spearlink-share.png",
    )
    expected_social_metadata = (
        f'<meta property="og:image" content="https://spearlinkcyber.com.au/{social_asset}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="627">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:image" content="https://spearlinkcyber.com.au/{social_asset}">',
    )
    for page in social_pages:
        if not page.is_file():
            continue
        content = page.read_text(encoding="utf-8")
        for metadata in expected_social_metadata:
            if metadata not in content:
                errors.append(f"{page.relative_to(root)}: social preview metadata missing")
                break

    homepage = root / "index.html"
    if homepage.is_file():
        homepage_content = homepage.read_text(encoding="utf-8")
        if "id=\"main\"" not in homepage_content:
            errors.append("index.html: #main target missing")
        for metadata in (
            '<title>Spearlink Cyber | Penetration Testing and Security Assurance</title>',
            '<meta property="og:title" content="Spearlink Cyber">',
            '<meta property="og:description" content="Security work that stands up to scrutiny.">',
            '<meta name="twitter:title" content="Spearlink Cyber">',
            '<meta name="twitter:description" content="Security work that stands up to scrutiny.">',
        ):
            if metadata not in homepage_content:
                errors.append("index.html: homepage positioning metadata missing")
                break
    redirect_targets = {
        "services": f"{base_path}/#services",
        "contact": f"{base_path}/#contact",
        "research-insights": f"{base_path}/research/",
        "coming-soon": f"{base_path}/#products",
    }
    for route, expected_redirect in redirect_targets.items():
        redirect = root / route / "index.html"
        if redirect.is_file() and expected_redirect not in redirect.read_text(encoding="utf-8"):
            errors.append(f"{route}/index.html: {expected_redirect} redirect missing")

    cname = root / "CNAME"
    if cname.is_file() and cname.read_text(encoding="utf-8").strip() != "spearlinkcyber.com.au":
        errors.append("CNAME does not contain the expected production domain")

    if asset_mode == "fingerprinted":
        public_text_files = [
            path
            for path in root.rglob("*")
            if path.is_file()
            and path.suffix.lower() in {".css", ".html", ".js", ".json", ".txt", ".xml"}
        ]
        public_text_content = "\n".join(
            path.read_text(encoding="utf-8", errors="ignore")
            for path in public_text_files
        )
        for relative_path in FINGERPRINTED_ASSETS:
            if relative_path in public_text_content:
                errors.append(f"unfingerprinted public reference remains: {relative_path}")

    for public_file in root.rglob("*"):
        if not public_file.is_file() or public_file.suffix.lower() not in {
            ".css", ".html", ".js", ".json", ".svg", ".txt", ".xml"
        }:
            continue
        public_content = public_file.read_text(encoding="utf-8", errors="ignore")
        for secret_pattern in SECRET_PATTERNS:
            if secret_pattern.search(public_content):
                errors.append(f"credential-shaped value found in {public_file.relative_to(root)}")
        if any(form.lower() in public_content.lower() for form in FORBIDDEN_DASH_FORMS):
            errors.append(f"em dash found in {public_file.relative_to(root)}")

    public_text = "\n".join(page.read_text(encoding="utf-8", errors="ignore") for page in pages).lower()
    for banned_reference in (
        "/assets/img/posts/",
        "/assets/images/",
        "chillin_on_a_cloud.jpg",
        "dissapointed.gif",
        "adventure_time_tv.jpg",
        "cloud_masta.png",
        "leazure.jpg",
        "where_are_the_clouds.jpg",
        "high_five.gif",
        "darren.png",
        "shocking_realisation.gif",
        "gandalf_boi.jpeg",
        "snail_or_lich.png",
        "neuron_activation.jpeg",
        "me_myteam.png",
        "quagmire.jpg",
        "have_at_thee.jpg",
    ):
        if banned_reference in public_text:
            errors.append(f"banned public reference found: {banned_reference}")

    if errors:
        print("Static deployment check failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    location = base_path or "/"
    print(
        f"Static deployment check passed: {len(pages)} HTML pages, "
        f"base path {location}, asset mode {asset_mode}, {artifact_bytes} bytes"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
