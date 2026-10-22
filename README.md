# QUB ML Lab website

Static site for the QUB Machine Learning Lab, served by GitHub Pages at
<https://qub-ml.github.io/>. No build step is required to publish: the HTML in
this directory is what gets served.

## Updating publications

`data/publications.json` is the single source of truth. After editing it, run:

```bash
python3 tools/build_publications.py
```

This rewrites two marked regions of `publications.html` in place — the visible
list and the `ScholarlyArticle` JSON-LD block — so the page stays static (good
for search engines) while the data lives in one file. The script is idempotent;
commit both the JSON and the regenerated HTML.

Manuscripts under review are deliberately not listed.

## Images

Photographs and diagrams are committed in two formats: a WebP used by the page
via `<picture>`, and a PNG/JPEG fallback that is also what Open Graph and
Twitter cards point at. To regenerate after replacing a source image:

```bash
cwebp -q 82 assets/research-map.png -o assets/research-map.webp
```

## Local preview

```bash
python3 -m http.server 8000
```
