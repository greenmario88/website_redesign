# website_redesign

## Scraper

Crawls https://candidpixelsbooth.com at runtime and saves its text and media as a content snapshot for the redesign.

Setup:

```
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
```

Run:

```
python -m scraper --out content
```

Flags: `--out DIR` (default `content`), `--start-url URL`, `--max-pages N` (default 300), `--delay SECONDS` (default 0.75, minimum 0.5), `--no-media`, `-v`.

Test:

```
python -m pytest scraper/tests
```

Output layout in `content/`:

- `pages/<slug>.json` and `pages/<slug>.md`: structured and Markdown versions of each page
- `raw/<slug>.html`: original HTML
- `media/` plus `media/manifest.json`: downloaded images and other files
- `site.json`: business info, nav, page list, skipped/error lists, media totals

The scraper respects robots.txt, waits between requests, and is safe to re-run (pages are rewritten, already-downloaded media is reused).

## Website (site/)

The redesigned static site lives in `site/` (committed, deployable as-is). It is generated from the `content/` snapshot by the `site_build/` package.

Build:

```
source .venv/bin/activate && python -m site_build
```

Flags: `--force` (regenerate all images).

Preview (serves `site/` as the web root):

```
python3 -m http.server 8000 -d site
```

Then open http://localhost:8000/.

Test:

```
python -m pytest site_build/tests
```

Deploy: upload the contents of `site/` to any static host.

Notes:

- The contact page (`/get-in-touch/#book`) embeds the owner's HoneyBook form (third-party JavaScript from widget.honeybook.com, loaded only on that page). All Book Now / Free Consultation buttons link there. The placement id is `HONEYBOOK_PLACEMENT_ID` in `site_build/config.py`. If you add a Content-Security-Policy, allow the HoneyBook script, frame and image hosts, plus the inline loader script (hash).
- `FEATURED_LABEL` in `site_build/config.py` sets the ribbon on the highlighted Gold pricing card (currently "Recommended"). Set it to an empty string to remove the ribbon and highlight.
