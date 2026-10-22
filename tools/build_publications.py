#!/usr/bin/env python3
"""Render data/publications.json into the static markup inside publications.html.

data/publications.json is the single source of truth. Run this after editing it:

    python3 tools/build_publications.py

The script rewrites the two marked regions of publications.html in place: the
visible publication list and the ScholarlyArticle JSON-LD block.
"""

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "publications.json"
PAGE = ROOT / "publications.html"
SITE = "https://qub-ml.github.io/"

HIGHLIGHT_AUTHOR = "Chen Feng"


def render_authors(authors):
    names = [
        f"<strong>{html.escape(a)}</strong>" if a == HIGHLIGHT_AUTHOR else html.escape(a)
        for a in authors
    ]

    if len(names) <= 2:
        return " and ".join(names)

    return f"{', '.join(names[:-1])}, and {names[-1]}"


def render_links(links, indent):
    if not links:
        return ""

    items = "\n".join(
        f'{indent}    <a href="{html.escape(link["url"])}" target="_blank" rel="noopener noreferrer">'
        f'{html.escape(link["label"])}</a>'
        for link in links
    )

    return f'\n{indent}<div class="pub-links">\n{items}\n{indent}</div>'


def render_list(publications):
    groups = {}
    for publication in publications:
        groups.setdefault(publication["year"], []).append(publication)

    blocks = []
    for year, items in groups.items():
        articles = []
        for publication in items:
            note = publication.get("note")
            note_markup = (
                f'\n                        <div class="pub-note">{html.escape(note)}</div>'
                if note
                else ""
            )
            articles.append(
                "                    <article class=\"pub-item\">\n"
                f'                        <div class="pub-title">{html.escape(publication["title"])}</div>\n'
                f'                        <div class="pub-authors">{render_authors(publication["authors"])}</div>\n'
                f'                        <div class="pub-venue">{html.escape(publication["venue"])}</div>'
                f"{note_markup}"
                f'{render_links(publication.get("links"), "                        ")}\n'
                "                    </article>"
            )

        blocks.append(
            f'                <h2 class="pub-year">{html.escape(year)}</h2>\n'
            "                <div class=\"pub-list\">\n"
            + "\n\n".join(articles)
            + "\n                </div>"
        )

    return "\n\n".join(blocks)


def render_jsonld(publications):
    graph = []
    for publication in publications:
        links = publication.get("links") or []
        graph.append(
            {
                "@type": "ScholarlyArticle",
                "headline": publication["title"],
                "author": [{"@type": "Person", "name": a} for a in publication["authors"]],
                "isPartOf": {"@type": "CreativeWork", "name": publication["venue"]},
                "url": links[0]["url"] if links else f"{SITE}publications.html",
            }
        )

    payload = json.dumps(
        {"@context": "https://schema.org", "@graph": graph}, indent=4, ensure_ascii=False
    )

    body = "\n".join("    " + line for line in payload.splitlines())
    return f'    <script type="application/ld+json">\n{body}\n    </script>'


def replace_region(source, name, replacement):
    pattern = re.compile(
        rf"<!-- {name}:start -->\n(?:.*?\n)?([ \t]*)<!-- {name}:end -->",
        re.DOTALL,
    )
    match = pattern.search(source)

    if not match:
        raise SystemExit(f"marker pair '{name}' not found in {PAGE.name}")

    indent = match.group(1)
    block = f"<!-- {name}:start -->\n{replacement}\n{indent}<!-- {name}:end -->"
    return source[: match.start()] + block + source[match.end() :]


def main():
    publications = json.loads(DATA.read_text(encoding="utf-8"))
    page = PAGE.read_text(encoding="utf-8")
    page = replace_region(page, "publications", render_list(publications))
    page = replace_region(page, "publications-jsonld", render_jsonld(publications))
    PAGE.write_text(page, encoding="utf-8")
    print(f"wrote {len(publications)} publications into {PAGE.name}")


if __name__ == "__main__":
    main()
