#!/usr/bin/env python3

"""Render the public case-note collection into a static Pages artifact."""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from html import escape
from pathlib import Path

from markdown_it import MarkdownIt


SITE_ROOT = Path(__file__).resolve().parent.parent
CONTENT_ROOT = SITE_ROOT / "content" / "cases"
CANONICAL_ORIGIN = "https://spearlinkcyber.com.au"
REQUIRED_SECTIONS = ("Description", "Impact", "Steps to reproduce", "Remediation")
SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
MARKDOWN = MarkdownIt("commonmark", {"html": False, "linkify": False})


@dataclass(frozen=True)
class Collection:
    content_root: Path
    route: str
    title: str
    description: str
    published: bool


AI_COLLECTION = Collection(
    CONTENT_ROOT,
    "/research/cases/",
    "AI security findings",
    "Examples of findings from AI security assessments, showing what we tested, what happened and why it mattered.",
    True,
)
WEB_COLLECTION = Collection(
    SITE_ROOT / "content" / "web-cases",
    "/research/web-findings/",
    "Web security findings",
    "Examples of findings from web security assessments, showing what we tested, what happened and why it mattered.",
    False,
)
COLLECTIONS = (AI_COLLECTION, WEB_COLLECTION)


@dataclass(frozen=True)
class Case:
    slug: str
    title: str
    shape: str
    body_html: str
    collection: Collection = AI_COLLECTION

    @property
    def route(self) -> str:
        return f"{self.collection.route}{self.slug}/"


def load_cases(collection: Collection = AI_COLLECTION) -> list[Case]:
    catalog = json.loads((collection.content_root / "index.json").read_text(encoding="utf-8"))
    if not isinstance(catalog, list) or not catalog:
        raise ValueError("case catalog must contain at least one case")

    cases: list[Case] = []
    seen_slugs: set[str] = set()
    seen_sources: set[str] = set()
    for entry in catalog:
        if not isinstance(entry, dict):
            raise ValueError("each case catalog entry must be an object")
        slug = entry.get("slug")
        source_name = entry.get("source")
        shape = entry.get("shape")
        if not isinstance(slug, str) or not SLUG_PATTERN.fullmatch(slug):
            raise ValueError(f"invalid case slug: {slug!r}")
        if slug in seen_slugs:
            raise ValueError(f"duplicate case slug: {slug}")
        if (
            not isinstance(source_name, str)
            or Path(source_name).name != source_name
            or not source_name.endswith(".md")
        ):
            raise ValueError(f"invalid case source: {source_name!r}")
        if source_name in seen_sources:
            raise ValueError(f"duplicate case source: {source_name}")
        if not isinstance(shape, str) or not shape.strip():
            raise ValueError(f"missing system shape for {slug}")

        source = collection.content_root / source_name
        raw = source.read_text(encoding="utf-8")
        lines = raw.splitlines()
        if not lines or not lines[0].startswith("# "):
            raise ValueError(f"{source_name}: first line must be the case title")
        title = lines[0][2:].strip()
        sections = tuple(re.findall(r"^## (.+)$", raw, flags=re.MULTILINE))
        if sections not in (REQUIRED_SECTIONS, REQUIRED_SECTIONS + ("Controls observed",), REQUIRED_SECTIONS + ("Controls described by the client",)):
            raise ValueError(
                f"{source_name}: expected sections {REQUIRED_SECTIONS} with an optional final controls section, got {sections}"
            )
        if "\u2014" in raw:
            raise ValueError(f"{source_name}: em dash is not used on this site")

        body_html = MARKDOWN.render("\n".join(lines[1:]).strip() + "\n")
        cases.append(Case(slug=slug, title=title, shape=shape, body_html=body_html, collection=collection))
        seen_slugs.add(slug)
        seen_sources.add(source_name)

    return cases


def page_head(title: str, description: str, route: str, page_type: str) -> str:
    full_title = escape(f"{title} | Spearlink Cyber", quote=True)
    title_value = escape(title, quote=True)
    description_value = escape(description, quote=True)
    canonical = escape(f"{CANONICAL_ORIGIN}{route}", quote=True)
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{full_title}</title>
    <meta name="description" content="{description_value}">
    <link rel="canonical" href="{canonical}">
    <meta property="og:type" content="{page_type}">
    <meta property="og:title" content="{title_value}">
    <meta property="og:description" content="{description_value}">
    <meta property="og:url" content="{canonical}">
    <meta property="og:image" content="{CANONICAL_ORIGIN}/assets/img/social/spearlink-share.png">
    <meta property="og:image:type" content="image/png">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="627">
    <meta property="og:image:alt" content="Spearlink">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:image" content="{CANONICAL_ORIGIN}/assets/img/social/spearlink-share.png">
    <meta name="twitter:image:alt" content="Spearlink">
    <link rel="icon" href="/favicon.ico">
    <link rel="icon" type="image/png" sizes="32x32" href="/assets/img/favicons/favicon-32x32.png">
    <link rel="icon" type="image/png" sizes="16x16" href="/assets/img/favicons/favicon-16x16.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/assets/img/favicons/apple-touch-icon.png">
    <link rel="stylesheet" href="/assets/css/site.css">
    <script src="/assets/js/analytics.js" defer></script>
  </head>
  <body>
"""


def site_header() -> str:
    return """    <header class="site-header article-site-header">
      <a class="brand" href="/" aria-label="Spearlink Cyber home"><img src="/assets/img/brand/spearlink-wordmark.png" alt="Spearlink"><span>CYBER</span></a>
      <nav aria-label="Primary navigation"><a href="/#services">Services</a><a href="/hello-operator/">Hello, Operator</a><a href="/research/" aria-current="page">Research</a><a href="/about/">About</a></nav>
      <a class="header-cta" href="mailto:sales@spearlinkcyber.com.au?subject=Assessment%20enquiry">Discuss an assessment</a>
    </header>
"""


def site_footer() -> str:
    return """    <footer class="site-footer">
      <a class="footer-brand" href="/"><img src="/assets/img/brand/spearlink-wordmark.png" alt="Spearlink"><span>CYBER</span></a>
      <div><a href="/#services">Services</a><a href="/hello-operator/">Hello, Operator</a><a href="/research/">Research</a><a href="/about/">About</a></div>
      <div><a href="mailto:sales@spearlinkcyber.com.au">sales@spearlinkcyber.com.au</a><span>© 2026 Spearlink Cyber</span></div>
    </footer>
  </body>
</html>
"""


def render_index(cases: list[Case], collection: Collection = AI_COLLECTION) -> str:
    rows = "\n".join(
        f"""          <article class="case-list-row">
            <h2><a href="{case.route}">{escape(case.title)}</a></h2>
          </article>"""
        for case in cases
    )
    return (
        page_head(
            collection.title,
            collection.description,
            collection.route,
            "website",
        )
        + site_header()
        + f"""    <main>
      <header class="research-index-hero case-index-hero">
        <a class="back-link" href="/research/">Research</a>
        <h1>{escape(collection.title)}.</h1>
        <p>{escape(collection.description)}</p>
      </header>
      <section class="case-index-list" aria-label="{escape(collection.title, quote=True)}">
{rows}
      </section>
    </main>
"""
        + site_footer()
    )


def render_case(case: Case) -> str:
    description = f"{case.shape}. A finding from a security assessment."
    return (
        page_head(case.title, description, case.route, "article")
        + site_header()
        + f"""    <main>
      <article class="research-article case-page">
        <header class="article-hero">
          <a class="back-link" href="{case.collection.route}">{escape(case.collection.title)}</a>
          <p class="article-category">Security finding</p>
          <h1>{escape(case.title)}</h1>
        </header>
        <div class="article-body case-body">
{case.body_html}
        </div>
      </article>
      <div class="case-page-end"><a class="text-link" href="{case.collection.route}">All findings</a></div>
    </main>
"""
        + site_footer()
    )


def extend_sitemap(output_root: Path, cases: list[Case], collection: Collection = AI_COLLECTION) -> None:
    sitemap_path = output_root / "sitemap.xml"
    sitemap = sitemap_path.read_text(encoding="utf-8")
    routes = ("/research/", collection.route, *(case.route for case in cases))
    entries = "".join(
        f"  <url><loc>{CANONICAL_ORIGIN}{route}</loc></url>\n"
        for route in routes
        if f"<loc>{CANONICAL_ORIGIN}{route}</loc>" not in sitemap
    )
    marker = "</urlset>"
    if sitemap.count(marker) != 1:
        raise ValueError("sitemap.xml must contain one closing urlset tag")
    sitemap_path.write_text(sitemap.replace(marker, entries + marker), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Spearlink case-note pages.")
    parser.add_argument("output_root", type=Path)
    arguments = parser.parse_args()
    output_root = arguments.output_root.resolve()
    if not output_root.is_dir():
        parser.error(f"artifact directory does not exist: {output_root}")

    for collection in COLLECTIONS:
        if not collection.published:
            continue
        cases = load_cases(collection)
        index_path = output_root / collection.route.strip("/") / "index.html"
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(render_index(cases, collection), encoding="utf-8")
        for case in cases:
            page = output_root / case.route.strip("/") / "index.html"
            page.parent.mkdir(parents=True, exist_ok=True)
            page.write_text(render_case(case), encoding="utf-8")
        extend_sitemap(output_root, cases, collection)
        print(f"Prepared {len(cases)} {collection.title.lower()} and the index")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
