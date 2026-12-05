# website_redesign

Requirements: Python 3.10+.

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
- `FEATURED_LABEL` in `site_build/config.py` sets the ribbon on the highlighted Gold pricing card and on the Gold option in the pricing builder (currently "Recommended"). Set it to an empty string to remove both ribbons and the highlight.

### Pricing builder

The `/pricing/` page is a step-by-step "Build & Price" builder. Step 1 holds the package and Instant Book cards, which are the starting-point choices. Without JavaScript the page shows all six cards in full (CSS only: `html:not(.js) .js-only` hides the interactive parts). There is no separate "Compare Packages" section or à la carte table any more; the builder shows the prices.

- All prices and rules live in `BUILDER` in `site_build/config.py`. The card copy for step 1 lives in `PACKAGE_CARDS` / `INSTANT_CARDS`. `site_build/pricing.py` validates the data on every build.
- The current prices are placeholders, tuned so each package saves about 10% against the same options bought a la carte. If prices change:
  - re-check that the node test's 9-11% savings assertion and its hard-coded expected totals still hold
  - re-check `priceRange` in `render.jsonld_localbusiness` (it should match `pricing.max_custom_total`, currently $1200 at the top).
- Backdrops are the owner's real photos, used whole (never cropped). To add or replace one:
  1. Add (or edit) its row in `_BACKDROP_TABLE` in `site_build/config.py`: `(level, id, display name)`. The id is kebab-case and the table is grouped by ascending level. `BUILDER["backdrops"]` is generated from it.
  2. Add its `BACKDROP_PHOTOS` entry (`file`, `alt`). The image entries and pictures are generated from it.
  3. Banner: each mock-up has the owner's printed name banner. If it runs along the bottom (which meets the booth), add a `BANNER_BOXES` box `[x0, y0, x1, y1]` (percent of the photo, measured from the original; x1 = y1 = 100) and a `BANNER_CLIPS` polygon (the slanted left edge). If it is at the top left, add the id to `NO_BANNER_IDS` instead. `validate_backdrop_photos` fails the build when a photo is in neither list, in both, or when a key is not in `BACKDROP_PHOTOS`.
  4. Put the original (landscape, width >= height) in `content/vendor/backdrops/` and add its row to `content/vendor/backdrops/SOURCE.md` (bytes, size, mode, sha256).
  5. Update the test lists: `TABLE` and `NO_BANNER` in `site_build/tests/test_builder.py`, and the counts (24 backdrops, 18 banners, 25 radios) there.
  6. Run `python -m site_build.build --force` (the build also removes derivative files it did not write, and regenerates a banner or crop when its box or crop changes).
  7. Check the stage in a browser: pick the backdrop in step 3 and look for the banner drawn over the booth's base and no floor pixels left of the banner's slanted edge.
- Backdrop prices: `BUILDER["backdrops"]` is built from `_BACKDROP_TABLE` by one comprehension that sets `"price": 100` for every photo (the "No backdrop" entry is `0`). To price a backdrop differently, change that expression (for example look the price up per id) rather than the table, then re-check the preset prices and the node test's savings assertion.
- Backdrop images load lazily: the stage photos (with their banners) and the 24 thumbnails are rendered inside `<template>` elements, and `builder.js` clones one in the first time it is needed (a stage photo when it is chosen, the thumbnails the chosen start shows, each time step 3 is shown; hidden thumbnails are never loaded). A visitor without JavaScript downloads no backdrop bytes.
- Tiers are cumulative: Bronze is included in Silver, Silver in Gold, and Gold (plus Green Screen) in Platinum. A package shows only the backdrops at or below its tier (`backdrop_level`; enforced by `backdropChoices` in `pricing.js`), so a package never adds a higher-tier backdrop. Build your own shows all backdrops plus "No backdrop". Ready-Set-Booth includes one Bronze backdrop and YOUR Booth includes none; on either, any other backdrop is $100.
- Budgets (checked by the build and the tests): all images 16 MiB (`IMAGE_BUDGET_BYTES`), all `backdrop-*` images 12 MiB (`BACKDROP_IMAGE_BUDGET_BYTES`), each `backdrop-*-160/320` file 40 KiB (`BACKDROP_THUMB_MAX_BYTES`), any image file under 400 KiB, inline `#builder-data` 8,192 bytes, `pricing.js` + `builder.js` 28,672 bytes, builder CSS block 12,288 bytes.
- "No backdrop (I'll provide my own)" is offered only for the starts in `own_backdrop_starts`.
- `content/vendor/` holds third-party images (the Salsa 2 booth) and the owner's backdrop photos. The Salsa 2 provenance is in `content/vendor/salsa-2/SOURCE.md`; the build crops that photo to the booth only (`IMAGES["salsa-2"].crop`) and the original is never modified. The owner's permission to publish the backdrops is recorded in `content/vendor/backdrops/SOURCE.md`.
- The pricing engine (`site_build/static/js/pricing.js`) is tested with `node:test`. pytest runs it when `node` (22) is on PATH. The direct command is:

```
BUILDER_DATA_JSON=<file with json.dumps(config.BUILDER)> node --test site_build/tests/js/*.test.cjs
```
