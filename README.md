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
