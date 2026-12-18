# QUB ML Lab website

Static site for the QUB Machine Learning Lab, served by GitHub Pages at
<https://qub-ml.github.io/>. No build step is required to publish: the HTML in
this directory is what gets served.

## Updating content

Content that appears in more than one place is written once in `data/` and
rendered into the pages by one script:

| Edit this | To change |
|---|---|
| `data/news.json` | News on the lab home page and on the personal site |
| `data/publications.json` | `publications.html`, and the selected papers on the personal site |
| `data/people.json` | Members and collaborators on `team.html` |
| `css/tokens.css` | Colours, type scale and corner radii of both sites |
| `NAV` in `tools/build.py` | The navigation menu of every page |

Then run:

```bash
python3 tools/build.py
```

It rewrites the marked regions (`<!-- news:start -->` … `<!-- news:end -->`,
and likewise `header`, `footer`, `members`, `collaborators`, `publications`,
`publications-jsonld`) in place, so the pages stay plain static HTML. It also
refreshes the stylesheet cache-busting query string from the CSS contents. The
script is idempotent; commit the data file together with the regenerated HTML.
Text outside the markers (research descriptions, the PI biography, the openings
page) is edited directly in the HTML.

The personal site (`mrchenfeng.github.io`) is built by the same run when its
checkout sits next to this one; otherwise pass `--personal PATH`, or
`--no-personal` to skip it. Both repositories then need their own commit.

**News** (`data/news.json`, newest first). `date` is `YYYY-MM`. `lab` is the
lab-site wording; `personal` holds the personal-site wording in English and
Chinese. Leave one out and the item is not shown on that site. The values are
HTML, so links and `&ldquo;` entities are allowed. The newest eight items are
shown on each site and the rest are folded.

**Publications** (`data/publications.json`). Manuscripts under review are
deliberately not listed. For a paper to appear under Selected Publications on
the personal site, add `"selected": true`, a short `"badge"` (e.g. `"CVPR
2026"`), optionally `"badge_tag"` (e.g. `"Oral"`), and `"authors_full"` if the
full names should be shown there instead of initials.

**People** (`data/people.json`). A member may have `"photo"` (a square image
under `assets/`) and `"url"`; without a photo the card shows initials.

## Images

The home-page illustration is drawn by a script, so it can be regenerated or
adjusted (colours, labels, the random seed) without an image editor:

```bash
python3 tools/draw_hero.py boundary assets/research-map.svg   # or: network
```

The page uses the SVG directly. `assets/research-map.png` is a rendering of the
same file for Open Graph and Twitter cards (which do not accept SVG); refresh it
after changing the SVG, for example with headless Chrome:

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars --force-device-scale-factor=2 --window-size=960,720 --screenshot="$PWD/assets/research-map.png" "file://$PWD/assets/research-map.svg"
```

The personal site keeps its own copy at `images/lab-research-map.svg`.

Photographs are committed in two formats: a WebP used by the page via
`<picture>`, and a JPEG fallback. To regenerate after replacing a source image:

```bash
cwebp -q 82 assets/gown-avatar.jpg -o assets/gown-avatar.webp
```

## Local preview

```bash
python3 -m http.server 8000
```
