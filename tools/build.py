#!/usr/bin/env python3
"""Build the generated parts of the lab site and of the personal site.

Everything that appears on more than one page, or on both sites, is written
once in data/ and rendered into marked regions of the static HTML:

    data/news.json           -> lab index.html, personal index.html
    data/publications.json   -> lab publications.html, personal index.html (selected)
    data/people.json         -> lab team.html
    css/tokens.css           -> copied to the personal site (shared design tokens)

It also rewrites the shared header, footer and stylesheet links of every lab
page, so the navigation lives in one place (NAV below).

    python3 tools/build.py                 # lab site + ../mrchenfeng.github.io if present
    python3 tools/build.py --personal PATH # personal site checkout elsewhere
    python3 tools/build.py --no-personal   # lab site only

A region looks like this in the HTML and is replaced in place, so the pages
stay plain static files that GitHub Pages serves as they are:

    <!-- news:start -->
    ...generated...
    <!-- news:end -->

The script is idempotent. Commit the data file together with the regenerated HTML.
"""

import argparse
import hashlib
import html
import json
import re
import shutil
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = "https://qub-ml.github.io/"
HIGHLIGHT_AUTHOR = "Chen Feng"

# Lab navigation: (file, label). The order here is the order in the menu.
NAV = [
    ("index.html", "Home"),
    ("research.html", "Research"),
    ("publications.html", "Publications"),
    ("team.html", "Team"),
    ("join.html", "Openings"),
]
LAB_PAGES = [name for name, _ in NAV] + ["404.html"]

NEWS_VISIBLE = 8  # newest items shown before the "earlier news" fold, on both sites
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_FULL = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]


# --------------------------------------------------------------------------- helpers

def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def replace_region(source, name, replacement, where):
    pattern = re.compile(
        rf"<!-- {re.escape(name)}:start -->\n(?:.*?\n)??([ \t]*)<!-- {re.escape(name)}:end -->",
        re.DOTALL,
    )
    match = pattern.search(source)
    if not match:
        raise SystemExit(f"marker pair '{name}' not found in {where}")
    indent = match.group(1)
    block = f"<!-- {name}:start -->\n{replacement}\n{indent}<!-- {name}:end -->"
    return source[: match.start()] + block + source[match.end():]


def asset_version(*paths):
    digest = hashlib.sha1()
    for path in paths:
        digest.update(path.read_bytes())
    return digest.hexdigest()[:10]


def month_label(iso, upper=False):
    year, month = iso.split("-")
    label = f"{MONTHS[int(month) - 1]} {year}"
    return label.upper() if upper else label


def check_news(news):
    dates = [item["date"] for item in news]
    for d in dates:
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", d):
            raise SystemExit(f"news date must be YYYY-MM, got {d!r}")
    if dates != sorted(dates, reverse=True):
        raise SystemExit("data/news.json must be ordered newest first")


def initials(name):
    parts = name.split()
    return (parts[0][0] + parts[-1][0]).upper()


# --------------------------------------------------------------------------- lab site

def lab_header(page):
    prefix = "/" if page == "404.html" else ""
    links = []
    for name, label in NAV:
        href = "/" if (prefix and name == "index.html") else f"{prefix}{name}"
        current = ' aria-current="page"' if name == page else ""
        links.append(f'                <a href="{href}"{current}>{label}</a>')
    home = "/" if prefix else "index.html"
    return (
        '    <header class="site-header">\n'
        '        <div class="nav-container">\n'
        f'            <a href="{home}" class="logo">QUB <span>ML Lab</span><small>since 2025.09</small></a>\n'
        '            <button class="nav-toggle" type="button" aria-controls="site-navigation" '
        'aria-expanded="false" aria-label="Open navigation">\n'
        '                <span></span>\n                <span></span>\n                <span></span>\n'
        '            </button>\n'
        '            <nav class="nav-links" id="site-navigation" aria-label="Main navigation">\n'
        + "\n".join(links) + "\n"
        '            </nav>\n'
        '        </div>\n'
        '    </header>'
    )


def lab_footer():
    return (
        '    <footer class="site-footer">\n'
        f'        <p>&copy; {date.today().year} QUB ML Lab. Directed by Dr. Chen Feng.</p>\n'
        '    </footer>'
    )


def lab_stylesheets(source, page, version):
    prefix = "/" if page == "404.html" else ""
    source = re.sub(r'[ \t]*<link rel="stylesheet" href="/?css/tokens\.css[^"]*">\n', "", source)
    links = (
        f'    <link rel="stylesheet" href="{prefix}css/tokens.css?v={version}">\n'
        f'    <link rel="stylesheet" href="{prefix}css/style.css?v={version}">'
    )
    source, count = re.subn(r'[ \t]*<link rel="stylesheet" href="/?css/style\.css[^"]*">', links, source)
    if count != 1:
        raise SystemExit(f"expected one style.css link in {page}, found {count}")
    return source


def lab_news(news):
    items = [item for item in news if item.get("lab")]

    def render(item, indent):
        return (
            f'{indent}<li>\n'
            f'{indent}    <span class="news-date">{month_label(item["date"])}</span>\n'
            f'{indent}    <span>{item["lab"]}</span>\n'
            f'{indent}</li>'
        )

    recent, older = items[:NEWS_VISIBLE], items[NEWS_VISIBLE:]
    out = ['            <ul class="news-list">']
    out += [render(item, "                ") for item in recent]
    out.append("            </ul>")
    if older:
        out.append('            <details class="news-archive">')
        out.append(f"                <summary>Earlier news ({len(older)})</summary>")
        out.append('                <ul class="news-list">')
        out += [render(item, "                    ") for item in older]
        out.append("                </ul>")
        out.append("            </details>")
    return "\n".join(out), len(items)


def lab_members(members):
    cards = []
    for m in members:
        note = f' ({html.escape(m["role_note"])})' if m.get("role_note") else ""
        tone = " avatar-blue" if "visiting" in m["role"].lower() else ""
        if m.get("photo"):
            avatar = (f'<img class="avatar avatar-photo" src="{html.escape(m["photo"])}" width="56" height="56" '
                      f'loading="lazy" decoding="async" alt="">')
        else:
            avatar = f'<span class="avatar{tone}" aria-hidden="true">{initials(m["name"])}</span>'
        name = html.escape(m["name"])
        if m.get("url"):
            name = f'<a href="{html.escape(m["url"])}" target="_blank" rel="noopener noreferrer">{name}</a>'
        rows = "\n".join(
            "                        <div>\n"
            f"                            <dt>{label}</dt>\n"
            f"                            <dd>{html.escape(m[key])}</dd>\n"
            "                        </div>"
            for key, label in (("joined", "Joined"), ("previous", "Previous institution"), ("research", "Research"))
            if m.get(key)
        )
        cards.append(
            '                <article class="member-card">\n'
            '                    <div class="member-head">\n'
            f'                        {avatar}\n'
            '                        <div>\n'
            f'                            <p class="member-status">{html.escape(m["role"])}{note}</p>\n'
            f'                            <h3>{name}</h3>\n'
            '                        </div>\n'
            '                    </div>\n'
            '                    <dl class="member-details">\n'
            f'{rows}\n'
            '                    </dl>\n'
            '                </article>'
        )
    return "\n".join(cards)


def lab_collaborators(collaborators):
    return "\n".join(
        '                <article class="card">\n'
        f'                    <h3><a href="{html.escape(c["url"])}" target="_blank" rel="noopener noreferrer">'
        f'{html.escape(c["name"])}</a></h3>\n'
        f'                    <p>{html.escape(c["affiliation"])}</p>\n'
        '                </article>'
        for c in collaborators
    )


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


def lab_publications(publications):
    groups = {}
    for publication in publications:
        groups.setdefault(publication["year"], []).append(publication)

    blocks = []
    for year, items in groups.items():
        articles = []
        for publication in items:
            note = publication.get("note")
            note_markup = (
                f'\n                        <div class="pub-note">{html.escape(note)}</div>' if note else ""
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


def lab_publications_jsonld(publications):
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
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=4, ensure_ascii=False)
    body = "\n".join("    " + line for line in payload.splitlines())
    return f'    <script type="application/ld+json">\n{body}\n    </script>'


def build_lab(news, publications, people):
    version = asset_version(ROOT / "css" / "tokens.css", ROOT / "css" / "style.css")
    news_markup, news_count = lab_news(news)
    for page in LAB_PAGES:
        path = ROOT / page
        source = path.read_text(encoding="utf-8")
        source = lab_stylesheets(source, page, version)
        source = replace_region(source, "header", lab_header(page), page)
        source = replace_region(source, "footer", lab_footer(), page)
        if page == "index.html":
            source = replace_region(source, "news", news_markup, page)
        elif page == "team.html":
            source = replace_region(source, "members", lab_members(people["members"]), page)
            source = replace_region(source, "collaborators", lab_collaborators(people["collaborators"]), page)
        elif page == "publications.html":
            source = replace_region(source, "publications", lab_publications(publications), page)
            source = replace_region(source, "publications-jsonld", lab_publications_jsonld(publications), page)
        path.write_text(source, encoding="utf-8")
    print(f"lab site: {len(LAB_PAGES)} pages, {news_count} news items, "
          f"{len(publications)} publications, {len(people['members'])} members")


# --------------------------------------------------------------------------- personal site

LINK_ICONS = {"code": "fas fa-code", "video": "fas fa-video"}


def personal_news(news):
    items = [item for item in news if item.get("personal")]
    out = []
    for index, item in enumerate(items):
        more = " news-more" if index >= NEWS_VISIBLE else ""
        out.append(
            f'                <div class="news-item{more}">\n'
            f'                    <span class="news-date">{month_label(item["date"], upper=True)}</span>\n'
            f'                    <span class="lang-en" lang="en">{item["personal"]["en"]}</span>\n'
            f'                    <span class="lang-zh" lang="zh-CN">{item["personal"]["zh"]}</span>\n'
            '                </div>'
        )
    hidden = len(items) - NEWS_VISIBLE
    if hidden > 0:
        out.append(
            '                <button type="button" class="news-toggle" id="news-toggle" aria-expanded="false" '
            'onclick="toggleNews()">\n'
            f'                    <span class="lang-en" lang="en"><span class="nt-more">Show earlier news ({hidden})</span>'
            '<span class="nt-less">Show less</span></span>\n'
            f'                    <span class="lang-zh" lang="zh-CN"><span class="nt-more">显示更早的动态（{hidden} 条）</span>'
            '<span class="nt-less">收起</span></span>\n'
            '                </button>'
        )
    return "\n".join(out), len(items)


def personal_publications(publications):
    cards = []
    for p in (p for p in publications if p.get("selected")):
        authors = ", ".join(
            f"<b>{html.escape(a)}</b>" if a == HIGHLIGHT_AUTHOR else html.escape(a)
            for a in p.get("authors_full", p["authors"])
        )
        tag = f'<span class="oral">{html.escape(p["badge_tag"])}</span>' if p.get("badge_tag") else ""
        links = "\n".join(
            f'                        <a href="{html.escape(link["url"])}" target="_blank" rel="noopener">'
            f'<i class="{LINK_ICONS.get(link["label"].lower(), "fas fa-file-lines")}" aria-hidden="true"></i> '
            f'{html.escape(link["label"])}</a>'
            for link in p.get("links") or []
        )
        links_markup = f'\n                    <div class="pub-links">\n{links}\n                    </div>' if links else ""
        cards.append(
            '                <div class="pub-item">\n'
            f'                    <div class="pub-venue-badge">{html.escape(p["badge"])}{tag}</div>\n'
            f'                    <div class="pub-title">{html.escape(p["title"])}</div>\n'
            f'                    <div class="pub-authors">{authors}</div>'
            f'{links_markup}\n'
            '                </div>'
        )
    return "\n".join(cards), len(cards)


def personal_footer(news):
    year, month = news[0]["date"].split("-")
    return (
        '    <footer class="site-footer">\n'
        f'        <span class="lang-en" lang="en">&copy; {date.today().year} Chen Feng &middot; '
        f'Last updated {MONTHS_FULL[int(month) - 1]} {year}</span>\n'
        f'        <span class="lang-zh" lang="zh-CN">&copy; {date.today().year} 冯晨 &middot; '
        f'最后更新：{year} 年 {int(month)} 月</span>\n'
        '    </footer>'
    )


def build_personal(site, news, publications):
    (site / "css").mkdir(exist_ok=True)
    shutil.copyfile(ROOT / "css" / "tokens.css", site / "css" / "tokens.css")
    version = asset_version(site / "css" / "tokens.css", site / "css" / "site.css")

    path = site / "index.html"
    source = path.read_text(encoding="utf-8")
    source, count = re.subn(r'(href="css/(?:tokens|site)\.css)(?:\?v=[^"]*)?"', rf'\1?v={version}"', source)
    if count != 2:
        raise SystemExit(f"expected tokens.css and site.css links in personal index.html, found {count}")
    news_markup, news_count = personal_news(news)
    pubs_markup, pubs_count = personal_publications(publications)
    source = replace_region(source, "news", news_markup, "personal index.html")
    source = replace_region(source, "publications", pubs_markup, "personal index.html")
    source = replace_region(source, "footer", personal_footer(news), "personal index.html")
    path.write_text(source, encoding="utf-8")
    print(f"personal site: {news_count} news items, {pubs_count} selected publications")


# --------------------------------------------------------------------------- entry point

def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--personal", type=Path, default=ROOT.parent / "mrchenfeng.github.io",
                        help="path to the personal site checkout (default: sibling directory)")
    parser.add_argument("--no-personal", action="store_true", help="build the lab site only")
    args = parser.parse_args()

    news = load("news.json")
    publications = load("publications.json")
    people = load("people.json")
    check_news(news)

    build_lab(news, publications, people)
    if args.no_personal:
        return
    if (args.personal / "index.html").exists():
        build_personal(args.personal, news, publications)
    else:
        print(f"personal site not found at {args.personal}; skipped (use --personal PATH)")


if __name__ == "__main__":
    main()
