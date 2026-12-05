# Spec: Pricing page "Build & Price" package builder

> **Read "Change request 4: builder refinements" at the end of this file first, then "Change request 3: builder revisions".** Where Change request 4 conflicts with anything earlier (including Change request 3, CR3-18 and CR3-19), Change request 4 wins. Where Change request 3 conflicts with anything before it (owner rules, planner decisions, §1–§12, Review-fix requirements), Change request 3 wins. All of their questions have been answered by the owner.

Branch `feature/package-builder` (based on `feature/modern-redesign`, PR #2). Replaces the body of `/pricing/` with a step-by-step builder (carousel) plus static package information. All prices and rules live in one place: `site_build/config.py`.

Before you start, run `git show feature/modern-redesign:.pipeline/spec.md` and keep its design system and conventions. (The planner had no shell and could not read it. The conventions below were inferred from the code. Where that spec is stricter, it wins.) The conventions are:
- Mobile-first CSS with breakpoints at 640, 900 and 1200px.
- Use the `:root` colour vars, 44px minimum touch targets, and a single stylesheet.
- No runtime dependencies. JS is ES5 style (`var`, IIFE, `'use strict'`).
- Use root-relative URLs.
- Every "Book Now" and "Free Consultation" link goes to `/get-in-touch/#book`, with no `target`.
- HoneyBook appears only on the contact page.
- Builds are deterministic, and the committed `site/` is rebuilt.

---

## Owner rules (all questions resolved; these are requirements)

**R1. Prices.** These are placeholders, set so that each package saves about 10% against the same options bought à la carte.

| Item | Price |
|---|---|
| Hours 1–3 | $100/hour |
| Hours 4–6 | $45/hour |
| Hour totals | 2h $200, 3h $300, 4h $345, 5h $390, 6h $435 |
| Instant Book extra hours | $45 each |
| Any backdrop, including Green Screen | $100 |
| "No backdrop (I'll provide my own)", Build your own only (R8) | $0 |
| Overlay | Standard $0, None $0, Custom $50 |
| Photo options | 1–2 free; choosing 3 or 4 adds a single $100 |
| All 6 filters | $120 |
| Live gallery | free |
| Live slideshow gallery | $50 |
| Customized screens | $100 |
| Virtual props | $25 |
| Survey mode | $220 |

À la carte equivalents of each package's contents (with Backdrop 1):

| Package | À la carte | Package price | Saving |
|---|---|---|---|
| Bronze | $445 | $400 | $45 |
| Silver | $665 | $600 | $65 |
| Gold | $890 | $800 | $90 |
| Platinum | $1110 | $1000 | $110 |

- A pristine preset shows the package price. Once anything changes, it shows the à la carte sum.
- While the package price applies, show the visible line "You save $X (about N%) with the <Label> package". X = à la carte equivalent − package price. N = `Math.round(100 * X / equivalent)`, which is 10 for all four packages.

**R2. Build your own.**
- Nothing is preselected.
- The visitor must choose at every step before moving on (R9). Next stays disabled, with a clear message, until the step has a valid choice.
- The Backdrop step includes "No backdrop (I'll provide my own)" at $0 (R8).
- At least one photo option is required.

**R3. Ready-Set-Booth** ($250 base).
- Backdrops 1–2 are included. Backdrop 3, Backdrop 4 or Green Screen adds $100.
- "No backdrop" is not offered (R8).
- "Name on photo template" is the Standard overlay. Custom adds $50, and None is a valid choice at $0.
- Extras and extra hours ($45 each, up to 6h) add on top of the base.

**R4. YOUR Booth** ($150 base).
- The backdrop defaults to "You provide" at $0. Renting any backdrop, Green Screen included, adds $100.
- The overlay offers only "You provide" ($0, the default) and Custom (+$50). Standard and None are not offered.
- Photo is included. The 3+ photo-options $100 rule applies.
- Extras and extra hours ($45 each, up to 6h) add on top of the base.

**R5. Bronze copy.** The card reads "Choice of 2 Bronze Level Backdrops". Bronze includes placeholders 1–2.

**R6. Image fallback: no default.** If Photobooth Supply Co has no clean front-view Salsa 2 product image with a transparent background:
- STOP the image and stage work.
- Report in changes.md every Salsa 2 image found: URL, size, mode, transparency result and view.
- Do not remove a background, edit pixels, or substitute another image.
- **Owner exception (approved):** the owner approved using `Salsa_2_Booth_A_1.png` cropped to the booth only. The crop is a straight rectangle over columns 484..600 and rows 295..871 of the 882x882 original. Columns 478..483 are fully transparent, so no carry-case pixels are included. Only cropping and resizing are allowed. A test checks the derivative contains the booth only.

**R7. Credit.** No caption or credit for the image.

**R8. "No backdrop" option.**
- "No backdrop (I'll provide my own)" (backdrop id `own`) is offered only when the starting point is Build your own.
- Packages and Ready-Set-Booth always include a backdrop and never show this option.
- YOUR Booth keeps its own "You provide" choice. This is the same id `own`, labelled "You provide the backdrop", and it is the included default.

**R9. Required choices.** These apply to every start:
- Hours, backdrop and overlay each need a selected radio.
- At least one photo option is required.
- The filters switch and the extras checkboxes may be left off without blocking.

A preset or Instant Book can become incomplete only by unchecking the last photo option.

---

## Planner decisions (from the owner's text; the owner may override)

- **D1.** The price depends only on the current selections. If a visitor reverts every change, the package price returns. The reset button does the same in one click.
- **D2.** Backdrop is single-select (radio).
- **D3.** A preset preselects the first backdrop in its level, which is Backdrop 1. Ready-Set-Booth also gets Backdrop 1. YOUR Booth gets "You provide".
- **D4.** Any backdrop within the preset's level is not a change. A backdrop above the level is a change.
- **D5.** Package information lives in two always-visible static sections below the builder:
  - "Compare Packages": the 4 package cards plus the 2 Instant Book cards, same card markup as today
  - "Build Your Own: À La Carte Prices" (a table).

  Why this satisfies "keep all information":
  - Every feature line stays visible to every visitor, crawlers and no-JS users. Nothing is behind a click.
  - The existing card formatting and the Gold ribbon are kept.
  - The same sections are the no-JS fallback.

  The builder links to `#packages` from step 1.
- **D6.** The builder section has no `hidden` attribute. CSS shows it only for JS users: `#build[data-builder] { display: none }` and `html.js #build[data-builder] { display: block }` (the `js` class is set in `<head>` before first paint). No-JS visitors never see it and use the static sections. This avoids a layout jump after first paint. `builder.js` does not touch `hidden` on `#build`.
- **D7.** No starting point is preselected. Next and the later step tabs stay disabled until one is chosen.
- **D8.** For Instant Book, the included photo option (Photo) and the included extras (Live gallery) show checked and disabled ("Included with <name>"). Backdrop and overlay stay changeable per R3/R4.
- **D9.** Compare cards keep "Custom Live Gallery" where the old copy had it. The builder option is "Live gallery".
- **D10.** The Gold card's "Live Slide Show Gallery" gets "(Smart TV must be Available)".
- **D11.** Add one line above the compare grid: "Every booth includes photos delivered by email or text."
- **D12.** Choosing a different starting point replaces all selections with that start's values and announces it.
- **D13.** The final step is called "Summary", never "Review". `test_forbidden_content` bans "review".
- **D14.** Start `custom` always prices à la carte, even if its contents equal a preset.
- **D15.** Instant Book photo options use the count rule over the whole selection. Ready-Set-Booth with Photo + GIF costs +$0, and with 3 options it costs +$100.

---

## 1. Files

**Modify:**
- `site_build/config.py`:
  - `ImageSource.dir`
  - `IMAGES["salsa-2"]`
  - `PICTURES["builder-stage"]`
  - `BACKDROP_LEVELS`, `BUILDER`, `PACKAGE_CARDS`, `INSTANT_CARDS`
  - the pricing `Page.description`
- `site_build/build.py`:
  - image source dir
  - copy two new JS files
  - new ctx tokens
  - per-page scripts
- `site_build/render.py`:
  - new fragment functions (§4)
  - `priceRange` (§9)
- `site_build/templates/base.html`: add `{{page_scripts}}` on the line after the `main.js` script tag.
- `site_build/templates/pricing.html`: full rewrite (§5).
- `site_build/templates/index.html`: teaser lead (§9).
- `site_build/static/css/styles.css` (§7).
- `site_build/tests/test_build.py`, `site_build/tests/test_site_extra.py` and `site_build/tests/test_images.py` (§10).
- `README.md` (§11).
- `site/`: regenerate with `python -m site_build` and commit.

**Create:**
- `site_build/pricing.py`: validation, hours price and JSON.
- `site_build/static/js/pricing.js`: the pure pricing engine (browser global plus CommonJS).
- `site_build/static/js/builder.js`: DOM wiring only.
- `site_build/tests/js/pricing.test.cjs`: the `node:test` suite.
- `site_build/tests/test_pricing_js.py`: pytest wrapper that runs node.
- `site_build/tests/test_builder.py`.
- `content/vendor/salsa-2/<original filename>`: the downloaded original, unmodified.
- `.pipeline/changes.md` (§12).

Do not edit `content/pages/*` or `content/media/*`.

---

## 2. Salsa 2 image

1. Fetch read-only with `curl -sSL --fail`, using a generic UA such as `site-build/1.0`. Make one request per URL.
   - First check `https://photoboothsupplyco.com/robots.txt` and record the result.
   - Download into a fresh empty scratch dir.
   - Candidate URL: `https://photoboothsupplyco.com/cdn/shop/files/Salsa_2_Booth_A_1.png`, with no `?width=` parameter.
   - Other candidates: the Salsa 2 images referenced by `https://photoboothsupplyco.com/pages/salsa-2` and `https://photoboothsupplyco.com/pages/salsa-2-pricing`.
2. Verify each candidate:
   - Open it with `python -I`, call Pillow `Image.open(p).verify()`, then reopen it.
   - Format must be PNG, WebP or JPEG.
   - Record the mode and size.
   - It is transparent only if the mode has alpha and all four corner pixels have alpha == 0.
   - Look at the image visually with the Read tool.
3. Selection: a clean, transparent-background front view of the whole booth. If none exists, follow **R6** and stop. No background removal, no substitution.
4. Save the original byte-for-byte to `content/vendor/salsa-2/<original filename>`. Never write derivatives there.
5. Config:
   - `ImageSource` gets `dir: str = "media"`. `build._make_images` uses `content / src.dir / src.file`. Favicons keep using `"media"`.
   - Add `IMAGES["salsa-2"] = ImageSource("salsa-2/<file>", (240, 480), ("png", "webp"), crop=<bbox>, dir="vendor")`.
   - `<bbox>` is the alpha bounding box (`im.getchannel("A").getbbox()`) as a literal tuple. Cropping is a pipeline step, not a pixel edit.
   - If any derivative is 400 KiB or larger (`MAX_IMAGE_FILE_BYTES`), drop the 480 width to 400 and note it in changes.md.
6. Add `PICTURES["builder-stage"] = PictureUse("salsa-2", "Salsa 2 photo booth", "(min-width: 900px) 58px, 39px", "stage__booth", eager=True, priority=False)`. Eager so the stage image is part of first paint.
7. Write source page URL, image URL, fetch time (UTC ISO-8601), sha256, bytes, pixel size, mode, the transparency result and the robots.txt result to changes.md.
8. Never hotlink. The output must contain no `photoboothsupplyco` string. No caption or credit (R7).

---

## 3. Single source of truth: `config.py`

All amounts are integer dollars. The structure must be JSON-serialisable, with no tuples inside `BUILDER`. List order is the display order.

```python
BACKDROP_LEVELS = ["bronze", "silver", "gold", "platinum"]   # ascending

BUILDER = {
  "hours": {"min": 2, "max": 6,
            "tiers": [{"first": 1, "last": 3, "per_hour": 100},
                      {"first": 4, "last": 6, "per_hour": 45}]},
  "backdrops": [   # placeholders: owner will replace label/price/level/swatch
    {"id": "backdrop-1", "label": "Backdrop 1 (placeholder)", "price": 100, "level": "bronze",   "swatch": "placeholder-1"},
    {"id": "backdrop-2", "label": "Backdrop 2 (placeholder)", "price": 100, "level": "bronze",   "swatch": "placeholder-2"},
    {"id": "backdrop-3", "label": "Backdrop 3 (placeholder)", "price": 100, "level": "silver",   "swatch": "placeholder-3"},
    {"id": "backdrop-4", "label": "Backdrop 4 (placeholder)", "price": 100, "level": "gold",     "swatch": "placeholder-4"},
    {"id": "green-screen", "label": "Green Screen",           "price": 100, "level": "platinum", "swatch": "green-screen"},
    {"id": "own", "label": "No backdrop (I'll provide my own)", "price": 0, "level": None,      "swatch": "own"},
  ],
  "own_backdrop_starts": ["custom", "your-booth"],     # R8: the only starts that offer backdrop "own"
  "overlays": [{"id": "standard", "label": "Standard",     "price": 0},
               {"id": "custom",   "label": "Custom",       "price": 50},
               {"id": "none",     "label": "None",         "price": 0},
               {"id": "own",      "label": "You provide",  "price": 0}],
  "overlay_choices": ["standard", "custom", "none"],   # default for custom + presets
  "photo": {"choices": [{"id": "photo", "label": "Photo"}, {"id": "gif", "label": "GIF"},
                        {"id": "boomerang", "label": "Boomerang"}, {"id": "video", "label": "Video"}],
            "free_up_to": 2, "surcharge": 100, "min": 1},
  "filters": {"label": "All 6 filters", "price": 120},
  "extras": [{"id": "live_gallery",  "label": "Live gallery",           "price": 0},
             {"id": "slideshow",     "label": "Live slideshow gallery", "price": 50, "note": "Smart TV must be available"},
             {"id": "screens",       "label": "Customized screens",     "price": 100},
             {"id": "virtual_props", "label": "Virtual props",          "price": 25},
             {"id": "survey",        "label": "Survey mode",            "price": 220}],
  "always_included": ["Receive photos by email or text"],
  "presets": [
    {"id": "bronze", "label": "Bronze", "price": 400, "backdrop_level": "bronze",
     "state": {"hours": 4, "backdrop": "backdrop-1", "overlay": "standard", "photo": ["photo", "gif"],
               "filters": False, "extras": ["live_gallery"]}},
    {"id": "silver", "label": "Silver", "price": 600, "backdrop_level": "silver",
     "state": {"hours": 4, "backdrop": "backdrop-1", "overlay": "standard", "photo": ["photo", "gif", "boomerang"],
               "filters": True, "extras": ["live_gallery"]}},
    {"id": "gold", "label": "Gold", "price": 800, "backdrop_level": "gold", "featured": True,
     "state": {"hours": 4, "backdrop": "backdrop-1", "overlay": "custom", "photo": ["photo", "gif", "boomerang", "video"],
               "filters": True, "extras": ["live_gallery", "slideshow", "screens", "virtual_props"]}},
    {"id": "platinum", "label": "Platinum", "price": 1000, "backdrop_level": "platinum",
     "state": {"hours": 4, "backdrop": "backdrop-1", "overlay": "custom", "photo": ["photo", "gif", "boomerang", "video"],
               "filters": True, "extras": ["live_gallery", "slideshow", "screens", "virtual_props", "survey"]}},
  ],
  "instant": [
    {"id": "ready-set-booth", "label": "Ready-Set-Booth", "price": 250, "included_hours": 2, "extra_hour_price": 45,
     "overlay_choices": ["standard", "custom", "none"],
     "overlay_labels": {"standard": "Standard (name on photo template)"},
     "included": {"backdrop_level": "bronze", "backdrops": [], "overlay": "standard",
                  "photo": ["photo"], "extras": ["live_gallery"]},
     "state": {"hours": 2, "backdrop": "backdrop-1", "overlay": "standard", "photo": ["photo"],
               "filters": False, "extras": ["live_gallery"]}},
    {"id": "your-booth", "label": "YOUR Booth", "price": 150, "included_hours": 2, "extra_hour_price": 45,
     "overlay_choices": ["own", "custom"],
     "backdrop_labels": {"own": "You provide the backdrop"},
     "included": {"backdrop_level": None, "backdrops": ["own"], "overlay": "own",
                  "photo": ["photo"], "extras": ["live_gallery"]},
     "state": {"hours": 2, "backdrop": "own", "overlay": "own", "photo": ["photo"],
               "filters": False, "extras": ["live_gallery"]}},
  ],
  "custom_start": {"hours": None, "backdrop": None, "overlay": None, "photo": [],
                   "filters": False, "extras": []},
}
```

Notes:
- For a preset, `featured` is honoured only when `FEATURED_LABEL.strip()` is non-empty. The label text is not stored in `BUILDER`.
- Backdrop choices for a start are every backdrop, except that `own` appears only when the start is in `own_backdrop_starts` (R8).
- A backdrop is included when either:
  - its id is in `included.backdrops` (instant only), or
  - its `level` is not None and `BACKDROP_LEVELS.index(level) <= index(backdrop_level)`.

  This gives:

  | Start | Backdrops included |
  |---|---|
  | Bronze | 1–2 |
  | Silver | 1–3 |
  | Gold | 1–4 |
  | Platinum | 1–4 and Green Screen |
  | Ready-Set-Booth | 1–2 |
  | YOUR Booth | own only |
- `null` in `custom_start` means "not chosen yet" (R2).
- Overlay `own` is only valid where it is listed in that start's `overlay_choices`, which means YOUR Booth only (R4).

`PACKAGE_CARDS` and `INSTANT_CARDS` hold the exact card copy. Items are `str` or `[str, [sub, …]]`. Text follows the current `pricing.html`, with every "Custom Lighting" line removed and these changes:

**Bronze** (400, term "4-hour rental"):
- **"Choice of 2 Bronze Level Backdrops"** (R5)
- "Template Overlay"
- "Receive Photos by Email or Text"
- "Photo Options:" with sub-items Photo and GIF
- "Live Gallery"

**Silver** (600):
- "Choice of Silver or Below Level Backdrop"
- "Template Overlay"
- "Custom Live Gallery"
- "Photo Options:" with sub-items Photo, GIF and Boomerang
- "Filters" with sub-item **"All 6 Filters"**

**Gold** (800):
- "Choice of Any Level Backdrop"
- "Custom Overlay"
- "Custom Live Gallery"
- "Live Slide Show Gallery (Smart TV must be Available)"
- "Customized Screens"
- "Virtual Props"
- "Photo Options:" with sub-items Photo, Boomerang, GIF and Video
- "Filters" with sub-item All 6 Filters

**Platinum** (1000):
- the current text minus Custom Lighting.

**Ready-Set-Booth / YOUR Booth:**
- the current text unchanged.

`site_build/pricing.py` (Python; not used at runtime by JS):
- `def validate_builder(data: dict, levels: list[str]) -> None` raises `ValueError` with a specific message when:
  - ids are duplicated within any list
  - a preset or instant `state` references an unknown backdrop, overlay, photo or extra id
  - an instant `included` references an unknown backdrop, overlay, photo or extra id
  - a state's overlay is not in that start's `overlay_choices`
  - a state's backdrop is `own` for a start not in `own_backdrop_starts`
  - `own_backdrop_starts` names an unknown start, or any preset or `ready-set-booth`
  - a preset's backdrop is outside its level
  - a preset or instant state's hours are not `min <= hours <= max`
  - a preset or instant state has fewer than `photo.min` photo options
  - the tiers do not cover `1..max` contiguously
  - any price is negative or not an int
  - a level is unknown
  - a backdrop with `level: None` has a non-zero price
  - `custom_start` has any non-null hours, backdrop or overlay, or any non-empty photo or extras.

  `build()` calls it first.
- `def hours_price(data: dict, hours: int) -> int` returns the à la carte hours price, summing the tier rate for each hour 1..h. It raises `ValueError` outside `[min, max]`.
- `def max_custom_total(data: dict) -> int` is used by the priceRange test. It is the max hours price plus:
  - the most expensive backdrop
  - the most expensive overlay
  - the photo surcharge
  - filters
  - all extras.

  With the R1 prices it returns 1200.
- `def builder_json(data: dict) -> str` returns `json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")`.

---

## 4. Rendering (`render.py`), following the `picture_html`/`honeybook_embed_html` style

- `package_cards_html(cards, presets, featured_label: str, pictures: dict) -> str`: reproduces today's card markup exactly:
  - `article.price-card[data-package][data-reveal]` with `id="package-<id>"`
  - the tier picture
  - an `h3`
  - `p.price` with "$400"
  - `p.price-card__term`
  - `p.price-card__intro` with "This package includes:"
  - `ul.feature-list` with a nested `ul`
  - `a.btn.btn--secondary` with "Free Consultation" and href `/get-in-touch/#book`.

  The Gold card gets `price-card--featured` and `p.price-card__ribbon` only when `featured_label` is non-empty. Escape all text.
- `instant_cards_html(cards, instant) -> str`: the same pattern as today's instant cards, with "Book Now" `btn--primary` and `id="package-<id>"`.
- `alacarte_table_html(data) -> str`: a `<table class="price-table">` with a `<caption>` and `<th scope>`. Rows, in order:
  - Hours 2/3/4/5/6 via `hours_price`: $200, $300, $345, $390, $435
  - one row per priced backdrop: $100
  - "No backdrop (I'll provide my own)": "Free (Build your own only)"
  - Template overlay: Standard Free, Custom +$50, None Free (overlay `own` is not listed)
  - Photo options: "1–2 options free; 3 or 4 options +$100"
  - All 6 filters: +$120
  - each extra: price, or "Free" for 0; the slideshow note goes in the cell.

  Under the table, one `<p>`: "2-hour minimum, 6-hour maximum. Hours 1–3 are $100/hour; hours 4–6 are $45/hour. Instant Book booths can add hours up to 6 at $45 per extra hour." Build every number from data.
- `builder_html(data, featured_label, stage_picture) -> str` renders the full builder markup (§6).

`build.py` additions:
- Copy `js/pricing.js` and `js/builder.js`.
- Add ctx keys:
  - `builder` and `package_cards`
  - `instant_cards` and `alacarte_table`
  - `builder_data`: `<script type="application/json" id="builder-data">…</script>`
  - `page_scripts`

  On the pricing page, `page_scripts` is two lines in this order:
  - `<script src="{asset_url pricing.js}" defer></script>`
  - `<script src="{asset_url builder.js}" defer></script>`

  On every other page all of these keys are `""`.

---

## 5. `pricing.html` structure (in order)

1. `section.page-header`: keep `<h1>Our Package Pricing</h1>`.
2. `section.section#build[aria-labelledby=build-title][data-builder]` containing `{{builder}}` and `{{builder_data}}`. `h2#build-title` is "Build &amp; Price Your Photo Booth".
3. `section.section#packages[aria-labelledby=packages-title]`:
   - `h2#packages-title` "Compare Packages"
   - `p` "Every booth includes photos delivered by email or text."
   - `div.pricing-grid` containing `{{package_cards}}`.
4. `section.section.section--tint#instant-book`: `h2` "Instant Book Booths" and `div.instant-grid` containing `{{instant_cards}}`.
5. `section.section#a-la-carte[aria-labelledby=alacarte-title]`: `h2` "Build Your Own: À La Carte Prices", then `{{alacarte_table}}`.
6. `section.cta-band`: "Not seeing what fits your needs? Click below and we will help to design your perfect photo booth package." Keep the "Free Consultation" button.
7. `section#faq`: keep every Q&A and its order, with these changes:
   - **How long is a rental?** "Bronze, Silver, Gold and Platinum packages are 4 hours. Ready-Set-Booth and YOUR Booth are 2 hours and can add hours up to 6 at $45 per extra hour. Custom builds are 2 to 6 hours: hours 1–3 are $100/hour and hours 4–6 are $45/hour."
   - **How do guests get their photos?** "Guests receive their photos by text and email. Every package and Instant Book booth includes a live gallery, and you can add one to a custom build at no charge."
   - **What photo options are there?** "Photo, GIF, Boomerang and Video. One or two options are free; choosing three or four adds $100. Bronze includes Photo and GIF, Silver adds Boomerang, and Gold and Platinum include all four."
   - **Do you offer a green screen?** "Yes. Green screen is one of our backdrop options ($100 in a custom build) and is included in the Platinum package."
   - **What do I need for the live slide show?** "A Smart TV must be available."
   - **Can you build a custom package?** "Yes. Use the builder above, or <a href="/get-in-touch/#book">Book a free consultation</a> and we will help design your perfect photo booth package." Keep the link text exactly; a test depends on it.
   - All other answers are unchanged.

No page may contain "lighting" (case-insensitive).

---

## 6. Builder markup and behaviour

### Layout

`div.builder` is a 2-column grid at ≥900px: `.builder__stage` on the left (sticky at `top: calc(var(--header-h) + 1rem)`), and `.builder__panel` on the right. Below 900px it is one column: a compact stage on top, the steps, and a total bar that is sticky at the bottom of the section.

### Stage

`div.stage` contains:
- `div.stage__backdrop[data-swatch]` (aria-hidden)
- `{{picture:builder-stage}}` centred in front of the backdrop
- `p.stage__caption` with the current backdrop label.

The caption reads:
- "No backdrop (I'll provide my own)" for `own` under Build your own
- "You provide the backdrop" under YOUR Booth
- nothing when no backdrop is chosen yet.

When the backdrop changes, set `data-swatch`. With nothing chosen, use `none`. Crossfade over .3s, or switch instantly under reduced motion.

Swatches are CSS only, each visibly distinct:
- `placeholder-1`: blue diagonal stripes
- `placeholder-2`: gold dots on cream
- `placeholder-3`: ink/cream checkerboard
- `placeholder-4`: blue-to-gold vertical gradient
- `green-screen`: solid `#00B140` (var `--color-chroma`)
- `own`: cream with a dashed ink-muted border
- `none`: plain cream.

The caption sits on a white pill.

### Total panel

`div.builder__total` is always visible. It contains:
- `p.builder__amount`: the total, or "—" before a start is chosen. For an incomplete custom build, it shows the running sum of chosen items.
- `p.builder__mode`, one of:
  - "Gold package price"
  - "Custom build: based on Gold" plus `button.btn.btn--secondary[data-reset]` "Reset to Gold package"
  - "Ready-Set-Booth $250 + extras"
  - "Build your own (à la carte)"
- `p.builder__savings`, shown only in package mode: "You save $90 (about 10%) with the Gold package", from `quote().savings`.
- a visually-hidden live region `p.visually-hidden[aria-live=polite][aria-atomic=true]#builder-live`.

### Steps

The form is `form.builder__form[novalidate]`, and submit is prevented. Above it sits:
- `nav[aria-label="Builder steps"] > ol.builder-steps` with one `button[type=button][data-goto=<step>]` per step, labelled "1. Start" and so on
- the current step carries `aria-current="step"`
- `p.builder__progress` with "Step 2 of 7".

The viewport is `div.builder__viewport` (`touch-action: pan-y`). Each step is `fieldset.builder-step#step-<id>[data-step=<id>]` with `legend.builder-step__legend[tabindex=-1]`. Only the current step is not `hidden`.

| # | id | Legend | Controls |
|---|---|---|---|
| 1 | `start` | Choose a starting point | Radio `name=start`: `custom` "Build your own", then `p` "Packages": bronze, silver, gold (ribbon `span.builder-option__ribbon` = FEATURED_LABEL if set), platinum, then `p` "Instant Book booths": ready-set-booth, your-booth. Each label shows its name, price ("$800" or "À la carte"), and term ("4-hour package" / "2-hour Instant Book"). Then `a[href="#packages"]` "Compare everything each package includes". |
| 2 | `hours` | Rental length | Radio `name=hours` for 2–6. Price text from `optionPrice`: à la carte "$345", or Instant Book "Included" / "+$45" / "+$90" / "+$135" / "+$180". |
| 3 | `backdrop` | Backdrop | Radio `name=backdrop`, rendered for every backdrop including `own`. JS hides (`hidden`) and disables the options not in `CPPricing.backdropChoices(data, start)`, so `own` shows only for Build your own and YOUR Booth (R8), and applies `backdrop_labels`. Each option has a swatch chip `span.swatch[data-swatch]`, the label, and "+$100" / "Free" or an "Included in <Label>" / "Included with <Label>" badge. |
| 4 | `overlay` | Template overlay | Radio `name=overlay`, rendered for all 4 overlay ids. JS hides (`hidden`) and disables those not in the current start's `overlay_choices`, and applies `overlay_labels`. Price text: "Free" / "+$50" / "Included". |
| 5 | `photos` | Photo options & filters | Checkboxes `name=photo`: Photo, GIF, Boomerang, Video. Hint (`aria-describedby`): "Choose at least 1. 1–2 options are free; 3 or 4 add $100." Then `input[type=checkbox][role=switch] name=filters` "All 6 filters (+$120)". |
| 6 | `extras` | Gallery & extras | Checkboxes `name=extras`, one per extra with "Free" / "+$50" / "+$100" / "+$25" / "+$220" and the slideshow note. Then a static line (not an input): "Receive photos by email or text: included with every booth". |
| 7 | `summary` | Summary | `ul.builder-summary` with one `li` per quote line ("label — $amount" / "Included" / "Free") and a total line, then the package note and savings line when they apply. Then `button[type=button][data-copy]` "Copy my build", `p[role=status]#builder-copy-status`, a hidden `textarea[readonly]#builder-copy-text`, and `a.btn.btn--primary[href="/get-in-touch/#book"]` "Book Now" with the note "Copy your build so you can share it with us when you book." |

Inputs:
- Every input has a unique `id` (`opt-<group>-<value>`) and a wrapping `label.builder-option`.
- Price text is inside the label.
- The native input stays in the accessibility tree: `position:absolute; opacity:0`, with styles via `.builder-option:has(input:checked)` and `:has(input:focus-visible)`.
- Included-and-locked inputs (D8) are `disabled`, labelled "Included with <name>".

### Required choices and navigation (R2, R9)

`div.builder__nav` holds:
- `button[data-prev]` "Back", hidden on step 1
- `button.btn--primary[data-next]` "Next", hidden on step 7, with `aria-describedby="builder-need"`
- `p#builder-need.builder__need` (not a live region).

When the current step is incomplete (`CPPricing.missing(data, state)` includes it):
- Next gets `disabled`.
- `#builder-need` shows the step message:
  - start: "Choose a starting point to continue."
  - hours: "Choose a rental length to continue."
  - backdrop: "Choose a backdrop to continue." Under Build your own it reads "Choose a backdrop, or No backdrop, to continue."
  - overlay: "Choose a template overlay to continue."
  - photos: "Choose at least one photo option to continue."

Otherwise the message is empty.

The filters switch and the extras checkboxes never block. Step-nav buttons are disabled for every step after the first incomplete step. Swipe forward obeys the same rule.

### `builder.js` behaviour

Start-up:
- Return early if `#build` or `window.CPPricing` is missing.
- Parse `#builder-data`.

Changes:
- Any input change: read the form into state, call `CPPricing.normalize`, then write back changes (included items re-checked). Re-render the stage, total, mode, savings, option price texts, badges, backdrop and overlay choice visibility, Next state, message and summary from `CPPricing.quote` and `CPPricing.missing`.
- Live region: update only when the total, mode or savings text changes, debounced 400ms. The format is "Total $935. Custom build: based on Gold." or "Total $800. You save $90 (about 10%) with the Gold package."
- Start change: state = `CPPricing.startState(data, id)` (D12), clearing all inputs first for `custom`. Announce "Selections set to Gold package." or "Build your own: choose an option at each step."
- Reset button: `startState` for the current preset. Focus moves to `p.builder__mode`, which has `tabindex=-1`.

Moving between steps (`goTo(index)`):
- show the target step and hide the old one
- update `aria-current` and the "Step n of 7" text
- focus the new legend with `{preventScroll: true}`
- scroll `#build` into view only if the legend is off-screen.

Animation:
- Slide uses `translate` over .3s.
- Under `prefers-reduced-motion: reduce`, swap instantly. CSS also disables transitions in the reduced-motion block.

Swipe:
- Track `pointerdown`/`pointerup` on `.builder__viewport` for `pointerType === 'touch'` only.
- If |dx| > 50 and |dx| > 1.5·|dy|, go next (left) or back (right).
- Respect the disabled state.

Keyboard:
- Tab, Space and Enter only.
- Arrow keys are native within radio groups. No global arrow-key handlers.
- Enter must not submit.

Copy my build:
1. `navigator.clipboard.writeText(CPPricing.summaryText(data, state))`.
2. On failure, or if unavailable, unhide the textarea with the text, select it, and try `document.execCommand('copy')`.
3. The status reads "Copied." or "Press Ctrl/Cmd+C to copy." Leave the textarea visible.

No `localStorage`, no URL state and no network calls.

### `pricing.js` engine (pure; no DOM, no globals except the export)

Wrap it in a UMD shim: `module.exports` under node, otherwise `window.CPPricing`.

State:
```
State = { start: 'custom'|presetId|instantId, hours: int|null, backdrop: id|null, overlay: id|null,
          photo: [ids in config order], filters: bool, extras: [ids in config order] }
```

Exports:
- `hoursPrice(data, hours) -> int`: à la carte, mirroring `pricing.hours_price`. Throws `RangeError` if hours is not an integer in [min, max].
- `startState(data, startId) -> State`: a deep copy of the preset or instant `state`, or of `custom_start`, with `start` set.
- `backdropChoices(data, startId) -> [id]`: all backdrop ids in config order, but `own` is included only if `startId` is in `own_backdrop_starts`.
- `overlayChoices(data, startId) -> [id]`: the instant entry's `overlay_choices`, else the top-level `overlay_choices`.
- `normalize(data, state) -> State`:
  - clamp non-null hours into [min, max] and round; `null` stays `null`
  - drop unknown ids
  - set the backdrop to `null` if it is not in `backdropChoices`
  - set the overlay to `null` if it is not in `overlayChoices`
  - sort photo and extras into config order
  - for instant starts, re-add `included.photo` and `included.extras`.

  It never fills unchosen values.
- `missing(data, state) -> [stepId]`, in step order:
  - `start` when there is no start
  - `hours` when hours is null
  - `backdrop` when the backdrop is null
  - `overlay` when the overlay is null
  - `photos` when the photo count is below `photo.min`.

  Filters and extras are never missing (R9).
- `isPackagePrice(data, state) -> bool`: true only when the start is a preset, the state is complete, and hours, overlay, filters, the photo set and the extras set all equal the preset `state`, and the backdrop is included (D4).
- `alacarteTotal(data, state) -> int`: sum of the à la carte lines, with unchosen items counting 0.
- `alacarteEquivalent(data, presetId) -> int`: `alacarteTotal` of the preset's `state`.
- `optionPrice(data, state, group, value) -> string`: display text for an option in the current context.
- `quote(data, state) -> {mode, startId, startLabel, basedOn, basePrice, savings, lines: [{key, label, amount, note}], total, complete}`:
  - **mode `alacarte`** (`start === 'custom'`), and **mode `custom`** (a preset whose `isPackagePrice` is false; `basedOn` is the preset label). Lines:
    - hours (`hoursPrice`, when chosen)
    - backdrop price (`own` = 0, "Free")
    - overlay price
    - photo (`surcharge` if count > `free_up_to`, else 0)
    - filters if on
    - each selected extra at its price
    - each `always_included` at 0 with the note "Included".

    `total` = `alacarteTotal`. `savings` = null.
  - **mode `package`**: first line "<Label> package" with amount = price, then every selected choice at 0 with the note "Included".
    - `total` = price
    - `savings = {amount: equivalent − price, percent: Math.round(100 * amount / equivalent), equivalent}`.
  - **mode `instant`**: first line "<Label>" with amount = price, then:
    - "N extra hour(s)" at (hours − included_hours) × extra_hour_price, if N > 0
    - backdrop: 0 with "Included" if included, else its price (+$100)
    - overlay: 0 with "Included" if equal to `included.overlay`, else its price (Custom +$50, None $0)
    - photo: count rule (D15/R4)
    - filters and non-included extras at their prices
    - included extras and always_included at 0.

    `total` is the sum. `savings` = null.
- `formatMoney(n) -> "$" + n`: no commas.
- `summaryText(data, state) -> string`, plain text with `\n` line breaks:
  - "My Candid Pixels photo booth build"
  - "Starting point: Gold package"
  - "Custom build: based on Gold" (when applicable)
  - one "- label: $X" or "- label: Included" line per quote line
  - "Package price applies: Gold package $800" and "You save $90 (about 10%) with the Gold package" (package mode)
  - "Total: $935".

---

## 7. CSS (`styles.css`)

- Add `[hidden] { display: none !important; }` near the top.
- Cards become `h3`: change `.price-card h2 { font-size … }` to `.price-card h2, .pricing-grid .price-card h3 { … }`, so the visual size is unchanged.
- Add a `/* Builder */` block before `/* Motion */`, styling:
  - `.builder`, `.builder__stage`, `.stage`, `.stage__backdrop`, `.stage__booth` (see owner decision A)
  - `.stage__caption`
  - `.swatch` and the `[data-swatch=…]` patterns
  - `.builder-steps`, `.builder-step`, `.builder-option` (min-height 44px, focus ring = the existing `:focus-visible` style)
  - `.builder-option__ribbon`, reusing the ribbon colours
  - `.builder__total`, `.builder__savings` (`--color-blue-dark`, weight 600)
  - `.builder__nav`, `.builder__need` (`--color-ink-muted`)
  - `.builder-summary`
  - `.price-table`: full width, zebra rows with `--color-white`/`--color-cream`, `th` left-aligned.
- Use only existing vars plus `--color-chroma: #00B140`.
- Extend the reduced-motion block to cover the stage crossfade and slide.
- No `data-reveal` inside `#build`.

---

## 8. Performance budget

- `pricing.js` + `builder.js` ≤ 24,576 B combined, unminified (raised from 20 KB so real backdrops and the helpers fit).
- Inline `#builder-data` ≤ 6,144 B (raised from 4 KB).
- Builder CSS ≤ 8 KB.
- Salsa derivatives: each < 400 KiB, and the total stays under `IMAGE_BUDGET_BYTES`.
- No new third-party requests, fonts or npm deps.
- The new scripts load only on `/pricing/` and are `defer`.

---

## 9. Other pages and metadata

Maximum totals at the R1 prices:

| Build | Breakdown | Max |
|---|---|---|
| Custom (`max_custom_total`) | 6h $435 + backdrop $100 + custom overlay $50 + photo $100 + filters $120 + slideshow $50 + screens $100 + props $25 + survey $220 | **$1200** |
| Ready-Set-Booth | $250 + 4 extra hours $180 + backdrop $100 + custom $50 + photo $100 + filters $120 + extras $395 | $1195 |
| YOUR Booth | the same as Ready-Set-Booth with a $150 base | $1095 |

The minimum is YOUR Booth at $150. A custom build starts at $200 (2h, no backdrop, Standard or None overlay, 1 photo option).

- **JSON-LD `priceRange`** in `render.jsonld_localbusiness`: change "$150–$1000" to **"$150–$1200"**.
- **`index.html` teaser lead:** `4-hour packages from $400 &middot; 2-hour Instant Book booths from $150 &middot; or build your own`. Both "from $" claims remain true. Do not add a "from $" price for custom builds.
- **Pricing `Page.description`:** "Build and price your photo booth rental in DFW: Bronze $400, Silver $600, Gold $800 and Platinum $1000 for 4 hours, 2-hour Instant Book booths from $150, or build your own à la carte." It makes no maximum claim, so it is still correct.
- Services, about and contact pages: no lighting or price claims. No change.
- `content/` snapshot: do not edit.

---

## 10. Tests

### `site_build/tests/js/pricing.test.cjs` (`node:test`, `node:assert/strict`)

It loads `../../static/js/pricing.js` via `require`, and reads data from the file at `process.env.BUILDER_DATA_JSON`. Expected values are hard-coded. Build states with a helper `st(start, overrides)` that starts from `startState` and applies overrides.

À la carte base used in cases 8–11: `custom`, 2h, backdrop-1, overlay none, 1 photo = $300.

| # | Case | Expected |
|---|---|---|
| 1 | `hoursPrice` 2, 3, 4, 5, 6 | 200, 300, 345, 390, 435 |
| 1 | `hoursPrice` 1, 7, 4.5 | throws `RangeError` |
| 2 | `normalize` hours 1 / 9 (also for Instant Book) | 2 / 6 |
| 2 | `normalize` hours `null` | stays `null` |
| 3 | Each preset's `startState` | mode `package`, totals 400, 600, 800, 1000 |
| 4 | `alacarteEquivalent` bronze, silver, gold, platinum | 445, 665, 890, 1110 |
| 4 | `quote().savings.amount` | 45, 65, 90, 110 |
| 4 | `quote().savings.percent` | 10 for all four |
| 4 | saving / equivalent, each package | ≥ 0.09 and ≤ 0.11 (explicit assertion) |
| 5 | Gold, 5h | custom 935 |
| 5 | Bronze + filters | 565 |
| 5 | Silver − Boomerang | 565 |
| 5 | Platinum − survey | 890 |
| 5 | Gold − virtual props | 865 |
| 5 | Gold, slideshow toggled off then on | package 800 (D1) |
| 6 | Silver + backdrop-3 | package 600 |
| 6 | Silver + backdrop-4 | custom 665 |
| 6 | Bronze + backdrop-3 | custom 445 |
| 6 | Gold + backdrop-4 | package 800 |
| 7 | Gold + green-screen | custom 890 |
| 7 | Platinum + green-screen | package 1000 |
| 7 | Bronze + green-screen | custom 445 |
| 7 | Silver + green-screen | custom 665 |
| 8 | Photo rule: 1 / 2 / 3 / 4 options | 300 / 300 / 400 / 400 |
| 9 | Base + filters | 420 |
| 10 | Overlay standard / none / custom | 300 / 300 / 350 |
| 11 | Extras: live_gallery / slideshow / screens / virtual_props / survey | +0 / +50 / +100 / +25 / +220 |
| 12 | Maximum à la carte (6h, priced backdrop, custom, 4 photos, filters, all extras) | 1200 |
| 12 | Minimum complete à la carte (2h, `own`, none, 1 photo) | 200 |

13. **Build your own completeness (R2, R9):**
    - `startState('custom')` has `missing` = `["hours","backdrop","overlay","photos"]` and `complete` false, and `normalize` leaves them null.
    - Choosing only hours 3 gives a running total of 300.
    - A full choice with 0 photos gives `missing` = `["photos"]`.
    - A full choice with 1 photo, filters off and no extras gives `missing` = `[]`.
    - Gold with all photos unchecked gives `missing` = `["photos"]`.

14. **Ready-Set-Booth:**

    | Case | Expected |
    |---|---|
    | pristine | 250, mode `instant` |
    | 4h | 340 |
    | 6h | 430 |
    | + filters + screens | 470 |
    | + GIF | 250 |
    | + GIF + Boomerang | 350 |
    | backdrop-2 | 250 |
    | backdrop-3 | 350 |
    | green-screen | 350 |
    | overlay custom | 300 |
    | overlay none | 250 |

    `normalize` re-adds Photo and live_gallery when they are removed.

15. **YOUR Booth:**

    | Case | Expected |
    |---|---|
    | pristine | 150 (backdrop `own`, overlay `own`) |
    | 3h | 195 |
    | 6h | 330 |
    | + slideshow | 200 |
    | backdrop-1 | 250 |
    | green-screen | 250 |
    | overlay custom | 200 |
    | + GIF | 150 |
    | + GIF + Boomerang | 250 |
    | + survey | 370 |

    `overlayChoices(data, 'your-booth')` deep-equals `["own","custom"]`. `normalize` sets overlay `standard` or `none` to null for YOUR Booth, which makes `overlay` missing.

16. **"No backdrop" availability (R8):**
    - `backdropChoices` does not contain `own` for bronze, silver, gold, platinum and ready-set-booth.
    - It does contain `own` for custom and your-booth.
    - For each of the 4 presets and Ready-Set-Booth, `normalize` of a state with backdrop `own` sets the backdrop to null and `missing` = `["backdrop"]`.

17. **Text output:**
    - `summaryText` for Gold 5h contains "Total: $935" and "Custom build: based on Gold".
    - For pristine Gold it contains "Package price applies: Gold package $800" and "You save $90 (about 10%) with the Gold package".
    - `formatMoney(1200) === "$1200"`.

### `site_build/tests/test_pricing_js.py`

- `pytest.skip` if `shutil.which("node")` is None.
- Write `json.dumps(config.BUILDER)` to `tmp_path`.
- Run `subprocess.run(["node", "--test", <cjs path>], env={**os.environ, "BUILDER_DATA_JSON": path}, capture_output=True, text=True, timeout=60)`.
- Assert `returncode == 0`. On failure, show stdout and stderr.

### `site_build/tests/test_builder.py` (uses `site_dirs`/`soup` from `test_build.py`)

Data and logic:
- `#builder-data` parses and equals `config.BUILDER`.
- `config.BUILDER["own_backdrop_starts"] == ["custom", "your-booth"]`.
- `validate_builder` passes on the real config. It raises on:
  - an unknown photo id in a preset
  - a preset backdrop outside its level
  - a preset or Ready-Set-Booth state with backdrop `own`
  - `own_backdrop_starts` containing `gold` or `ready-set-booth`
  - a negative price
  - non-contiguous tiers
  - a non-null `custom_start.hours`
  - a preset with 0 photos
  - YOUR Booth state overlay `standard`
  - a `level: None` backdrop with a non-zero price.
- `pricing.hours_price` returns 200, 300, 345, 390 and 435, and raises at 1 and 7.
- `pricing.max_custom_total(config.BUILDER) == 1200`.

Builder markup:
- `#build` has no `hidden` attribute; CSS keyed on `html.js` shows it. `#packages`, `#instant-book` and `#a-la-carte` do not.
- 7 `fieldset.builder-step`, each with a `legend`, in the order start, hours, backdrop, overlay, photos, extras, summary. Only start is not hidden in the static HTML.
- No `input` inside `#build` has `checked` in the static HTML (R2, D7).
- Radio names are as in §6, and all ids are unique.
- The step nav has 7 buttons with one `aria-current="step"`.
- `#builder-live` has `aria-live="polite"`.
- `#builder-need` exists and Next has `aria-describedby="builder-need"`.
- Backdrop radios include exactly one value `own`, labelled "No backdrop (I'll provide my own)". The other non-Green-Screen labels contain "(placeholder)".

Static tables:
- The à la carte table hour cells read $200, $300, $345, $390 and $435.
- The table contains "+$100" for photo options, "+$120" for filters, and "+$220" for survey.
- Card prices are $400, $600, $800, $1000, $250 and $150.
- The Bronze card contains "Choice of 2 Bronze Level Backdrops".

Copy and content:
- No "lighting" anywhere in the site output.
- No "Choice of 1-2".
- Silver's nested list contains "All 6 Filters".
- The FAQ contains "2 to 6 hours", "$45 per extra hour" and "adds $100".

Scripts and image:
- Script tags for `pricing.js` and `builder.js` appear only on `pricing/index.html`, in order, both `defer`.
- `#build` contains an `img` with alt "Salsa 2 photo booth".
- The vendor source file exists.
- No `photoboothsupplyco` in the output.
- No caption or credit text mentioning "Photobooth Supply".
- No salsa derivative is ≥ `MAX_IMAGE_FILE_BYTES`.

Metadata and size:
- JSON-LD `priceRange == "$150–$1200"`.
- `assets/js/pricing.js` + `builder.js` ≤ 24576 bytes; `#builder-data` ≤ 6144 bytes.

### Updates to existing tests

- `test_build.py::test_pricing_facts`: Silver assertion becomes "All 6 Filters".
- `test_build.py::test_expected_files`: add both JS files.
- `test_build.py::test_empty_featured_label_hides_ribbon`: also assert no `.builder-option__ribbon`.
- `test_site_extra.py::test_booking_cta_counts`: pricing becomes `(4, 5)`.
- `test_images.py`: `ImageSource().dir` defaults to `"media"`.

All tests must pass on the fresh build and the committed `site/`. Run `python -m pytest site_build/tests` after `python -m site_build`.

---

## 11. README

Under "Website (site/)", add a "Pricing builder" subsection covering:
- Prices and rules live in `BUILDER` in `site_build/config.py`, and card copy lives in `PACKAGE_CARDS`/`INSTANT_CARDS`.
- Current prices are placeholders, tuned so packages save about 10%. If prices change:
  - re-check that the node test's 9–11% savings assertion and expected totals still hold
  - re-check `priceRange`.
- To replace a placeholder backdrop, edit `label`, `price`, `level` and `swatch`, and add matching `[data-swatch]` CSS. Real backdrop photos would need a follow-up.
- "No backdrop" is offered only for the starts in `own_backdrop_starts`.
- `content/vendor/` holds third-party images (Salsa 2), with provenance in `.pipeline/changes.md`.
- JS engine tests run under pytest when `node` (22) is on PATH. The direct command is `BUILDER_DATA_JSON=<file> node --test site_build/tests/js/pricing.test.cjs`.
- `FEATURED_LABEL` now controls the Gold card ribbon and the Gold builder option ribbon.

---

## 12. `.pipeline/changes.md` (written by you)

It should contain:
- the files changed or created
- image provenance (§2.7), or the R6 stop report
- the derivative sizes
- the JS and CSS byte sizes against the budget
- the test results
- any deviation from this spec.

---

## Review-fix requirements (owner decisions, added after review)

- **A. Salsa image size.** The displayed booth is capped so it stays sharp (the source is a single 116x576 image).
  - Desktop (>= 900px): `.stage__booth` max height 18rem (288 CSS px = 576 device px at DPR 2). The stage `min-height` shrinks to suit (22.5rem).
  - Mobile: 12rem.
  - `sizes` matches the single 116w image: `(min-width: 900px) 58px, 39px`.
- **B. Step bar.** 900-1199px: a 4 + 3 grid of pills. >= 1200px: all 7 on one row (tighter padding and gap). Labels stay "1. Start" etc. Verified at 900, 1024, 1199, 1200 and 1366.
- **C. Copy not in the spec is removed.**
  - No "Choose everything yourself" under Build your own.
  - No screen-reader messages "Selections set/reset to <X>".
  - The live region announces only the total and price mode ("Total $800. You save ..." / "Total $935. Custom build: based on Gold."). Choosing a start or resetting always announces the new total (forced, even if the text is unchanged).
- **#builder-data now includes `levels`** (`BUILDER["levels"] = BACKDROP_LEVELS`, ascending). `pricing.js` uses it for "backdrop within level". `validate_builder` requires `data["levels"] == levels` and rejects any preset or Instant Book `backdrop_level` that is not in levels or that no backdrop uses.
- **Copy fallback.** The textarea is hidden and cleared (and the status cleared) on every render, so a stale build is never shown.
- **Python 3.10+** (no backslashes inside f-string expressions).

---

## Change request 3: builder revisions

Where this section conflicts with anything above, this section wins. Everything above that it does not contradict still applies. That includes `levels` in `BUILDER` and its validation, the live-region rules (C), the copy-fallback rule, Python 3.10+, D1, D2, D4, D8, D9, D10, D12, D13, D14 and D15. Review-fix A's height caps still apply; CR3-10 replaces how the stage is sized.

Every item below is an owner decision or an accepted planner decision. Nothing is open.

### CR3-0. Owner decisions (requirements)

- **O1.** Remove the à la carte price table (`#a-la-carte`) from /pricing/.
- **O2.** The Compare Packages content moves into the builder. That means:
  - the 4 package cards and the 2 Instant Book cards, with full feature lists, tier badges and the Gold ribbon
  - the step-1 starting-point choices become these cards.

  All information is kept. Step 1 must be usable on mobile. Without JS, every card's full information must still be shown.
- **O3.** Filters move from the photo step to the Extras step. It is the same "All 6 filters" switch, at $120.
- **O4.** Hours becomes an `input type=range` slider from 2 to 6 in steps of 1.
  - Packages set it to 4 and Instant Book sets it to 2. Both count as chosen.
  - For Build your own, the slider must be touched first. The total starts at $0, and Next stays blocked until the visitor moves or taps the slider. A tick tap counts.
- **O5.** "Photo Options" is renamed "Capture Types" everywhere: the builder step (now step 4), the cards and the FAQ. It is multi-select (Photo, GIF, Boomerang, Video). At least 1 is required, and choosing 3 or 4 adds a single $100.
- **O6.** "Overlay" is renamed "Guest Photos" and becomes step 5. The steps are now: 1 Start, 2 Hours, 3 Backdrop, 4 Capture Types, 5 Guest Photos, 6 Extras, 7 Summary. Options and defaults:
  - Every start except YOUR Booth offers Standard Template ($0), Custom Photo Template (+$50) and None ($0).
  - YOUR Booth offers Standard Template ($0), Custom Photo Template (+$50) and You Provide ($0).
  - Standard Template is the default, including for Build your own. YOUR Booth defaults to You Provide.
  - Presets keep their current overlay: Gold and Platinum include Custom.
  - Ready-Set-Booth's builder label for Standard is "Standard Template (name on photo)". (Owner correction: identical to the card wording, in both card and builder.)
- **O7.** Card and FAQ wording:

  | Old | New |
  |---|---|
  | "Template Overlay" | "Standard Template" |
  | "Custom Overlay" | "Custom Photo Template" |
  | "Name on Photo Template" (Ready-Set-Booth card) | "Standard Template (name on photo)" |
  | "Any graphics or overlays wanted on the photo template" (YOUR Booth card) | "Your own photo template" |
  | "Photo Options:" | "Capture Types:" |
  | Gold "Choice of Any Level Backdrop" | "Choice of Gold or Below Level Backdrop" |
  | Bronze "Choice of 2 Bronze Level Backdrops" | "Choice of 4 Bronze Level Backdrops" |
  | Ready-Set-Booth "Choice Between 2 Backdrops" | "Choice of any Bronze Level Backdrop" |

  The FAQ uses the same terms (CR3-7).
- **O8.** Real backdrops replace the placeholders. The tier split in CR3-2.5 is **APPROVED**, display names included.
  - Every backdrop is $100 à la carte.
  - Tier inclusion is cumulative: Bronze ⊂ Silver ⊂ Gold ⊂ Platinum, and Platinum includes Green Screen.
  - Ready-Set-Booth includes one backdrop from any of the 4 Bronze; any other costs +$100.
  - "No backdrop" is offered only for Build your own. YOUR Booth keeps "You provide".
  - The photos are used **whole, uncropped**, with the room, stand and name banner.
  - The stage shows the chosen photo behind the Salsa 2. The picker shows thumbnails grouped by tier, with Bronze first.
  - The owner confirms they have permission to publish the photos.
- **O9.** Package prices and savings are unchanged: Bronze 445/400/45, Silver 665/600/65, Gold 890/800/90, Platinum 1110/1000/110. The maximum à la carte total is still $1200, the minimum is $150 (YOUR Booth) and a complete custom build starts at $200. `priceRange` stays "$150–$1200".

### CR3-1. Earlier text that is superseded

- **R1:**
  - The overlay row becomes the Guest Photos row from O6.
  - "Photo options" becomes "Capture types".
  - The "with Backdrop 1" note means "with Antique White Wood".
  - The table rows in §4 are gone.
- **R2:**
  - Build your own now has Guest Photos preselected (Standard Template).
  - Hours stay unchosen until the slider is touched (O4).
  - "At least one photo option" now reads "at least one capture type".
- **R3:**
  - Any of the 4 Bronze backdrops is included; every other backdrop costs +$100.
  - Overlay is replaced by Guest Photos (O6).
- **R4:** YOUR Booth now also offers Standard Template, and its labels are as in O6.
- **R5:** Replaced by O7 and O8. Bronze includes all 4 Bronze backdrops.
- **R9:** The "selected radio" rule for hours becomes: hours are set by a package or Instant Book start, or by touching the slider.
- **D3:**
  - Presets and Ready-Set-Booth preselect `antique-white-wood`.
  - YOUR Booth keeps `own`.
- **D5, D6, D11:**
  - The static sections `#packages`, `#instant-book` and `#a-la-carte` are removed.
  - The `#packages` link is removed.
  - The no-JS approach is CR3-8.
  - The D11 line moves into step 1.
- **D7:** Still true for the start. After a start is chosen, inputs are filled from `startState`.
- **§3:** `BUILDER` changes are in CR3-3. The full card copy is in CR3-3.4.
- **§4:** Replaced by CR3-6.
- **§5:** Replaced by CR3-7.
- **§6:**
  - The stage section is replaced by CR3-10.
  - Step rows 1–6 of the step table are replaced by CR3-8, CR3-9, CR3-10 and CR3-11.
  - The `need` messages are replaced by CR3-12.
- **§7:**
  - Remove the swatch placeholders, `--color-chroma`, `.price-table` and the `#build[data-builder]` display rules.
  - The rest of §7 is replaced by CR3-13.
- **§8:** Budgets are replaced by CR3-14.
- **§10:** Changes are in CR3-15.
- **§11:** Changes are in CR3-16.
- **Review-fix A:** the stage `min-height` (22.5rem) is replaced by the square frame in CR3-10. The 12rem and 18rem booth caps become `max-height`.
- **Review-fix B:** The labels are now "4. Capture Types" and "5. Guest Photos". See CR3-13 for wrapping.

### CR3-2. Backdrop photos

**2.1 Originals.** Copy the 24 files byte-for-byte into `content/vendor/backdrops/`, flat, keeping their original basenames (spaces and "(1)" included). The 4 Bronze files come from the owner's `Selected/Bronze/` folder and the other 20 from `Selected/`. Never write derivatives into `content/vendor/backdrops/`.

**2.2 `content/vendor/backdrops/SOURCE.md`.**
- Line 1: "Backdrop photos provided by the site owner (Candid Pixels), copied unchanged on <UTC date>."
- Line 2: "The owner confirmed on 2026-12-04 that they have permission to publish these photos on candidpixelsbooth.com."
- Then a table with one row per file:
  - basename
  - original relative path (`Selected/…` or `Selected/Bronze/…`)
  - bytes
  - pixel size
  - Pillow mode
  - sha256

Do not write absolute local paths or user names.

**2.3 Verify before deriving.** For each file:
- Run `Image.open(p).verify()`, then reopen it.
- Format must be JPEG and size must be 1280x1280 or 1629x1500.
- Record the mode and any ICC profile description.
- **If any file is not mode `RGB`** (for example CMYK) or carries a non-RGB ICC profile, STOP and report it in changes.md. `images._save` copies the source ICC profile onto the output, so a CMYK profile would corrupt colours. Do not add colour conversion without approval.

**2.4 No crop.** Every backdrop is used whole. There is no `crop=` on any backdrop `ImageSource`.

**2.5 Backdrop table (APPROVED).**
- Bronze is the owner's selection; Silver, Gold and Platinum are the approved split.
- Display names are the names printed on each photo's banner.
- The order within a tier is the display order.
- An `id` is the kebab-case display name, with "&" written as "and".

| Tier | id | Display name | Source file | Alt text (stage image) |
|---|---|---|---|---|
| Bronze | `antique-white-wood` | Antique White Wood | AntiqueWhiteWood.jpg | Whitewashed horizontal wood planks |
| Bronze | `elegant-lights-and-greenery` | Elegant Lights & Greenery | ElegantLightsAndGreenery (1).jpg | Sheer white curtain with strands of fairy lights and a garland of greenery along the top |
| Bronze | `gold-foil` | Gold Foil | GoldFoil.jpg | Textured metallic gold surface |
| Bronze | `red-rose-wall` | Red Rose Wall | REDROSEWALL.jpg | Wall of densely packed red roses |
| Silver | `barn-door` | Barn Door | BarnDoor.jpg | Weathered grey barn doors with X-braced planks and iron hinges |
| Silver | `earth-tone-portrait` | Earth Tone Portrait | EarthTonePortrait.jpg | Mottled mauve and brown painted portrait canvas |
| Silver | `emerald-watercolor` | Emerald Watercolor | EmeraldWatercolor.jpg | Deep emerald green watercolor wash with flecks of gold leaf |
| Silver | `hedge` | Hedge | Hedge.jpg | Dense wall of small green leaves |
| Silver | `light-rock-wall` | Light Rock Wall | LIGHTROCKWALL.jpg | Stacked wall of pale stone blocks |
| Silver | `old-brick-wall` | Old Brick Wall | OldBrickWall.jpg | Old brick wall with chipped white paint over red bricks |
| Gold | `blue-lights` | Blue Lights | Pillow_BlueLights.jpg | Blue room lit by rows of glowing neon light bars |
| Gold | `color-smoke` | Color Smoke | COLORSMOKE.jpg | Swirls of pink, blue, yellow and orange ink smoke on white |
| Gold | `floating-lights` | Floating Lights | FloatingLights.jpg | Hanging light bulbs and golden bokeh lights against a dark night background |
| Gold | `gold-light-bokeh` | Gold Light Bokeh | GoldLightBokeh.jpg | Golden light rays with sparkles and soft bokeh |
| Gold | `luxury-marble-swirl` | Luxury Marble Swirl | LuxuryMarbleSwirl.jpg | Pale blue marble swirl with gold leaf flecks |
| Gold | `red-walkway` | Red Walkway | RedWalkway.jpg | Red runway lined with spotlights shining toward a red backdrop |
| Gold | `sweet-dream-bokeh` | Sweet Dream Bokeh | SWEETDREAMBOKEH.jpg | Soft pale blue drapes with glowing yellow bokeh lights |
| Platinum | `an-antique-love` | An Antique Love | AnAntiqueLove.jpg | Marquee LOVE letters with glowing bulbs in front of a distressed brick wall and wooden floor |
| Platinum | `autumn-balloon-arch` | Autumn Balloon Arch | AutumnBalloonArch (1).jpg | Arch of white balloons with gold leaves, string lights and pumpkins in front of a gold curtain |
| Platinum | `bohemian-wedding` | Bohemian Wedding | BohemianWedding (1).jpg | Macramé hanging with pink and cream roses on a whitewashed brick wall |
| Platinum | `firefly-wedding-arch` | Firefly Wedding Arch | FIREFLYWEDDINGARCH (1).jpg | Draped wedding arch under a tree with fairy lights and hanging lanterns at dusk |
| Platinum | `royal-blue-and-floral` | Royal Blue & Floral | ROYALBLUEFLORAL.jpg | Navy blue wall with a floral garland across the top and gold frames holding flowers |
| Platinum | `wedding-courtyard` | Wedding Courtyard | WEDDING COURTYARD.jpg | Courtyard with hanging pink and purple flowers and white floral columns around a white floor |
| Platinum | `green-screen` | Green Screen | GreenScreen.jpg | Plain chroma-key green screen |

Counts: Bronze 4, Silver 6, Gold 7, Platinum 7 (including Green Screen). Total 24.

Each alt text describes the printed backdrop design. The stage caption shows the name, and the mock-up room around the backdrop is not described.

**2.6 Config (`config.py`).**
- Add `BACKDROP_PHOTOS: dict[str, dict]`. It maps each backdrop id with a level to `{"file": <basename>, "alt": <alt text>}`. It lists all 24, in BUILDER order.
- For each entry, generate the IMAGES and PICTURES entries in a loop after `IMAGES`/`PICTURES`, following the `EVENT_ALTS` loop pattern:
  - `IMAGES[f"backdrop-{id}"] = ImageSource(f"backdrops/{file}", (160, 320, 640, 960), ("jpg", "webp"), dir="vendor")`
  - `PICTURES[f"backdrop-thumb-{id}"] = PictureUse(f"backdrop-{id}", "", "(min-width: 640px) 128px, 30vw", "backdrop-thumb__img")`. The thumbnail alt is empty because the radio's visible name already labels it.
  - `PICTURES[f"backdrop-stage-{id}"] = PictureUse(f"backdrop-{id}", alt, "(min-width: 1200px) 502px, (min-width: 900px) 42vw, 360px", "stage__photo-img")`
  - Neither PictureUse is eager.
- `BACKDROP_PHOTOS` is not part of `BUILDER` and is not embedded in `#builder-data`.

**2.7 Loading behaviour.** `picture_html` already gives `loading="lazy"` to non-eager pictures. All 24 stage pictures and all 24 thumbnails are server-rendered inside elements that are `hidden` (display:none) until needed, so the browser fetches none of them up front:
- Before a start is chosen, no backdrop image is requested.
- After a preset or Ready-Set-Booth is chosen, only the default backdrop's stage image is requested.
- Thumbnails are requested only when step 3 is shown.
- Each stage image is requested when its backdrop is first shown.

### CR3-3. `config.BUILDER`

```python
BUILDER = {
    "levels": BACKDROP_LEVELS,
    "hours": <unchanged>,
    "backdrops": [   # {id, label, price, level} only; "swatch" is removed
        {"id": "own", "label": "No backdrop (I'll provide my own)", "price": 0, "level": None},
        # then the 24 rows of CR3-2.5 in table order, each {"id", "label": <display name>, "price": 100, "level": <tier>}
    ],
    "own_backdrop_starts": ["custom", "your-booth"],
    "overlays": [{"id": "standard", "label": "Standard Template", "price": 0},
                 {"id": "custom", "label": "Custom Photo Template", "price": 50},
                 {"id": "none", "label": "None", "price": 0},
                 {"id": "own", "label": "You Provide", "price": 0}],
    "overlay_choices": ["standard", "custom", "none"],
    "photo": <unchanged>, "filters": <unchanged>, "extras": <unchanged>, "always_included": <unchanged>,
    "presets": <unchanged except every state "backdrop": "antique-white-wood">,
    "instant": [
        # ready-set-booth: unchanged except
        #   "overlay_labels": {"standard": "Standard Template (name on photo)"},
        #   "state"."backdrop": "antique-white-wood"
        # your-booth: unchanged except "overlay_choices": ["standard", "custom", "own"]
    ],
    "custom_start": {"hours": None, "backdrop": None, "overlay": "standard",
                     "photo": [], "filters": False, "extras": []},
}
```

3.1 Internal ids and keys stay the same, which keeps the diff small:
- input names `photo`/`overlay`
- state keys `photo`/`overlay`
- data keys `photo`/`overlays`/`overlay_choices`
- overlay ids `standard`/`custom`/`none`/`own`

Only the step ids and the visible text change. The `photo.choices` labels (Photo, GIF, Boomerang, Video) are unchanged.

3.2 The inclusion this gives:

| Start | Included |
|---|---|
| Bronze | the 4 Bronze backdrops |
| Silver | + the 6 Silver backdrops |
| Gold | + the 7 Gold backdrops |
| Platinum | all 24 priced backdrops, including Green Screen |
| Ready-Set-Booth | any 1 of the 4 Bronze |
| YOUR Booth | `own` only |

3.3 Byte size: `#builder-data` is expected to be about 5.5 KB. The budget is in CR3-14.

3.4 Full card copy (replace `PACKAGE_CARDS` and `INSTANT_CARDS` items; titles, terms, leads and intros are unchanged):
- **Bronze:** "Choice of 4 Bronze Level Backdrops", "Standard Template", "Receive Photos by Email or Text", `["Capture Types:", ["Photo", "GIF"]]`, "Live Gallery"
- **Silver:** "Choice of Silver or Below Level Backdrop", "Standard Template", "Custom Live Gallery", `["Capture Types:", ["Photo", "GIF", "Boomerang"]]`, `["Filters", ["All 6 Filters"]]`
- **Gold:** "Choice of Gold or Below Level Backdrop", "Custom Photo Template", "Custom Live Gallery", "Live Slide Show Gallery (Smart TV must be Available)", "Customized Screens", "Virtual Props", `["Capture Types:", ["Photo", "Boomerang", "GIF", "Video"]]`, `["Filters", ["All 6 Filters"]]`
- **Platinum:** "Choice of Any Level Backdrop (Including Green Screen)", "Custom Photo Template", "Custom Live Gallery", "Live Slide Show Gallery (Smart TV must be Available)", "Customized Screens", "Virtual Props", "Survey Mode", `["Capture Types:", ["Photo", "Boomerang", "GIF", "Video"]]`, `["Filters", ["All 6 Filters"]]`
- **Ready-Set-Booth:** "Choice of any Bronze Level Backdrop", "2 Hour Rental", "Standard Template (name on photo)", "Receive Photos by Text & Email", `["Capture Types:", ["Photo"]]`, "Live Gallery"
- **YOUR Booth:**
  - "YOUR Booth includes:" group unchanged ("The Photo Booth being dropped off, set up, and torn down.", "2 Hour Rental", "Receive Photos by Text & Email", "Live Gallery")
  - "You provide:" group: "Backdrop", "Your own photo template".

### CR3-4. `site_build/pricing.py`

Keep all existing checks, including the `levels` checks from the review fixes, with these changes:
- Replace the `custom_start` check with:
  - `hours` is None
  - `backdrop` is None
  - `photo` and `extras` are empty
  - `filters` is False
  - `overlay` is in the top-level `overlay_choices`.
- New check: every backdrop id matches `^[a-z0-9]+(-[a-z0-9]+)*$`. The ids are used in image keys, file names and HTML ids.
- `hours_price`, `max_custom_total` (still 1200) and `builder_json` are unchanged.

### CR3-5. `static/js/pricing.js`

- `missing()` returns these step ids, in this order: `start`, `hours` (hours null), `backdrop`, `capture` (photo count below min), `guest-photos` (overlay null).
- `quote()` builds its lines in this order, keeping the same keys:
  1. base (package or instant)
  2. hours. This line is present in package mode too, at 0 with "Included", as today.
  3. `backdrop`: "Backdrop – <label>"
  4. `photo`: "Capture Types – Photo, GIF"
  5. `overlay`: "Guest Photos – <overlayLabel>"
  6. filters
  7. extras
  8. always-included

  Amounts and notes are unchanged.
- `optionPrice(d, s, 'hours', h)`:
  - **custom start:** `money(hoursPrice(h))`, for example "$345". This is unchanged.
  - **instant:** "Included" when h ≤ included_hours, else "+$N". This is unchanged.
  - **preset (new):**
    - If `h === preset.state.hours`, return "Included".
    - Otherwise let `Δ = quote(d, normalize(d, s with hours h)).total − quote(d, normalize(d, s with hours preset.state.hours)).total`.
    - Return "+$Δ" when Δ ≥ 0, else "−$|Δ|" with U+2212.
    - Examples, pristine Gold: 2 → "−$55", 3 → "+$45", 4 → "Included", 5 → "+$135", 6 → "+$180".
    - Examples, pristine Bronze: 2 → "−$100", 3 → "+$0", 5 → "+$90".
    - Example, Gold + `wedding-courtyard`: 5 → "+$45".
- Nothing else changes. `summaryText` picks up the new labels through `quote`.

### CR3-6. `render.py` and `build.py`

- **Delete:**
  - `alacarte_table_html`
  - the `package_cards`, `instant_cards` and `alacarte_table` ctx keys in `build.py`
  - the `{{package_cards}}`, `{{instant_cards}}` and `{{alacarte_table}}` tokens.
- **Change:** `package_cards_html(cards, presets, featured_label, pictures) -> str` and `instant_cards_html(cards, instant) -> str` now emit the start-card markup in CR3-8. Escape all text.
- **Change:** the signature becomes `builder_html(data: dict, featured_label: str, pictures: dict, package_cards: list, instant_cards: list) -> str`.
  - It takes the booth picture from `pictures["builder-stage"]`.
  - It takes the backdrop pictures from `pictures[f"backdrop-thumb-{id}"]` and `pictures[f"backdrop-stage-{id}"]`.
  - It calls the two card functions for step 1.
- **`STEPS`** (id, nav label, legend):

  ```python
  [("start", "Start", "Choose a starting point"), ("hours", "Hours", "Rental length"),
   ("backdrop", "Backdrop", "Backdrop"), ("capture", "Capture Types", "Capture Types"),
   ("guest-photos", "Guest Photos", "Guest Photos"), ("extras", "Extras", "Gallery & extras"),
   ("summary", "Summary", "Summary")]
  ```

  Every legend gets `id="step-<id>-legend"`.
- **`build.py`:**
  - Call `builder_html(C.BUILDER, featured, pictures, C.PACKAGE_CARDS, C.INSTANT_CARDS)`.
  - Leave the image loop as it is. It already iterates `C.IMAGES`.
  - Add a budget check after the image step: `sum(size of assets/img/backdrop-*) > C.BACKDROP_IMAGE_BUDGET_BYTES` raises `RuntimeError`.

### CR3-7. `pricing.html` (in order)

1. `section.page-header`: unchanged.
2. `section.section#build[aria-labelledby=build-title][data-builder]`: `h2#build-title` "Build &amp; Price Your Photo Booth", then `{{builder}}` and `{{builder_data}}`. The section is visible with and without JS (CR3-8).
3. `section.cta-band`: unchanged.
4. `section#faq`: unchanged, except:
   - **What capture types are there?** (was "What photo options are there?") "Photo, GIF, Boomerang and Video. One or two capture types are free; choosing three or four adds $100. Bronze includes Photo and GIF, Silver adds Boomerang, and Gold and Platinum include all four."
   - **What is YOUR Booth?** "YOUR Booth is a drop-and-go DIY option: we drop off, set up and tear down the booth. You provide the backdrop, and you can provide your own photo template or choose a Standard Template or Custom Photo Template."

There is no `#packages`, `#instant-book` or `#a-la-carte`. The visible text of /pricing/ must contain no "overlay" and no "photo option" (both case-insensitive).

### CR3-8. Step 1: cards in the builder, mobile and no-JS

**Approach.** The cards are rendered once, inside step 1, and are the start choices. Each card stays an `article.price-card` with all its text. A visually hidden radio and a `label` on the title make it selectable.

Why: a `<label>` cannot legally contain headings or lists, so the cards cannot simply become labels. Keeping one copy of the markup avoids duplicate ids and duplicate content for crawlers.

**Mobile.** Feature lists collapse per card only when JS is on and the viewport is below 900px. The collapse is driven by CSS, so there is no layout shift. A toggle button opens each list.

Why:
- 6 full cards are about 2,500px tall on a phone, and the Next button sits below them. Collapsing them keeps name, price, term, ribbon and badge scannable.
- At 900px and above, and without JS, the lists are always fully shown.

**Step-1 markup:**

```html
<legend class="builder-step__legend js-only" id="step-start-legend" tabindex="-1">Choose a starting point</legend>
<p class="builder-note">Every booth includes photos delivered by email or text.</p>
<div class="builder-options start-custom js-only">{Build your own: the existing label.builder-option, value "custom", "À la carte"}</div>
<p class="builder-group">Packages</p>
<div class="pricing-grid start-cards">{package_cards_html}</div>
<p class="builder-group">Instant Book booths</p>
<div class="instant-grid start-cards">{instant_cards_html}</div>
```

**Package card** (Bronze, Silver, Gold, Platinum, in `PACKAGE_CARDS` order):

```html
<article class="price-card start-card[ price-card--featured]" data-package="gold" id="package-gold">
  <p class="price-card__ribbon">Recommended</p>   <!-- only when featured and FEATURED_LABEL non-empty -->
  <input class="start-card__input" type="radio" name="start" value="gold" id="opt-start-gold" aria-describedby="start-price-gold">
  {pictures["tier-gold"]}
  <h3><label for="opt-start-gold">Gold Package</label></h3>
  <p class="price" id="start-price-gold">$800</p>
  <p class="price-card__term">4-hour rental</p>
  <p class="start-card__selected" aria-hidden="true">Selected</p>
  <button type="button" class="start-card__toggle" aria-expanded="false" aria-controls="start-details-gold">Show what's included</button>
  <div class="start-card__details" id="start-details-gold">
    <p class="price-card__intro">This package includes:</p>
    <ul class="feature-list">…CR3-3.4 items…</ul>
  </div>
  <a class="btn btn--secondary" href="/get-in-touch/#book">Free Consultation</a>
</article>
```

**Instant card:** the same, except:
- no ribbon, no tier picture and no term
- the `lead` paragraph, if any, comes after `.price`
- `start-card__details` wraps every group (intro + list)
- the CTA is `a.btn.btn--primary` "Book Now".

No `data-reveal` anywhere inside `#build`. The CTAs stay, so the booking-CTA counts on /pricing/ stay at (4 Book Now, 5 Free Consultation).

**No-JS (CSS only, no `<noscript>`):**
- Remove `#build[data-builder]{display:none}` and `html.js #build[data-builder]{display:block}`. `#build` is always displayed.
- Mark these with class `js-only`:
  - `.builder__stage`
  - the step `nav`
  - `.builder__progress`
  - `.builder__nav`
  - `.start-custom`
  - the step-1 legend.
- Add `html:not(.js) .js-only, html:not(.js) .start-card__input, html:not(.js) .start-card__selected, html:not(.js) .start-card__toggle { display: none !important; }`.
- Add `html:not(.js) .builder { display: block; }`.
- Steps 2–7 are already `hidden` in the static HTML.
- Without JS, then, the page shows:
  - the h2 and the D11 note
  - the "Packages" and "Instant Book booths" group labels
  - all 6 cards in full, with ribbon, badges, every feature line and the CTAs.
- Card grids keep the `.pricing-grid` (1 / 2 / 4 columns) and `.instant-grid` rules when JS is off.

**With JS:**
- `html.js .builder .pricing-grid, html.js .builder .instant-grid`: 1 column below 640px, 2 from 640–899px, 1 from 900–1199px and 2 from 1200px.
- `html.js .builder .price-card--featured { transform: none; }`, so the scaled card does not overlap a neighbour.
- `html.js .builder .tier-badge`: displayed at 3rem.
- Selected card: `.start-card:has(.start-card__input:checked)` gets `border-color: var(--color-blue-dark)` and `box-shadow: inset 0 0 0 1px var(--color-blue-dark)`, and shows `.start-card__selected` (the word "Selected", so the state is not shown by colour alone; it matters because Gold already has a blue border).
- Focus: `.start-card:has(.start-card__input:focus-visible)` gets the existing focus ring.
- Radio input: `position:absolute; opacity:0; width:1px; height:1px`.
- Collapse:
  - `.start-card__toggle { display:none }`
  - `@media (max-width: 899.98px) { html.js .start-card__toggle { display:inline-flex; min-height:44px } html.js .start-card:not(.is-open) .start-card__details { display:none } }`.

**builder.js for cards:**
- **Toggle click:** toggle `is-open` on the card, set `aria-expanded`, and set the text to "Show what's included" or "Hide what's included". Selection does not change.
- **Card click:** if the target is not inside `a, button, input, label`, call `input.click()`, which fires the existing `change`.
- **Keyboard:** native radio-group arrows move between cards, and Tab moves to the toggle and the CTA.
- **Start change:** do not change `is-open`.

### CR3-9. Step 2: hours slider

**Markup** (`min`, `max` and `step` come from `data.hours`):

```html
<div class="hours-slider">
  <p class="hours-slider__value" aria-hidden="true"><span data-hours-text>2 hours</span> <span class="builder-option__price" data-hours-price></span></p>
  <input type="range" class="hours-slider__input" id="opt-hours" name="hours" min="2" max="6" step="1" value="2"
         aria-labelledby="step-hours-legend" aria-valuetext="2 hours">
  <ol class="hours-slider__ticks" aria-hidden="true"><li data-hours="2">2h</li><li data-hours="3">3h</li><li data-hours="4">4h</li><li data-hours="5">5h</li><li data-hours="6">6h</li></ol>
</div>
```

**Chosen vs untouched.**
- `state.hours` is an int (chosen) or `null` (untouched).
- A package start sets 4 and an Instant Book start sets 2. Both are chosen.
- Build your own starts untouched: `custom_start.hours` is null.
- JS keeps a flag `hoursChosen`. On every start change it is set to `startState(...).hours !== null`.
- The flag becomes true, and hours take the slider's value, on any of:
  - the slider's `input`, `change` or `click` event (a tap or click on the track counts even if the value stays 2)
  - a tick click
  - `keyup` of ArrowLeft, ArrowRight, ArrowUp, ArrowDown, Home, End, PageUp or PageDown on the slider.
- `readForm` returns `hours = hoursChosen ? parseInt(slider.value, 10) : null`.

**How the untouched state looks.** The wrapper has class `is-untouched` while `state.hours` is null:
- The thumb is drawn at `min` (2). `.hours-slider.is-untouched .hours-slider__input { opacity: .55; }`.
- `[data-hours-text]` reads "Not chosen yet", and `[data-hours-price]` is empty.
- No tick has `is-current`.
- The total panel shows "$0" with "Build your own (à la carte)". Other chosen items, such as Standard Template at $0, add nothing.
- Next is disabled, and `#builder-need` reads "Use the slider to choose a rental length to continue."
- Later step tabs stay disabled.

Once chosen:
- remove `is-untouched`
- the tick for the current value gets class `is-current` (weight 700, `--color-blue-dark`)
- the value line shows "N hours" and the price text.

**How it is announced.**
- `aria-valuetext` is "Not chosen yet" while untouched. A screen reader on focus says "Rental length, slider, Not chosen yet".
- Next is described by `#builder-need`, so a screen reader hears the instruction on Next.
- When the slider is touched, the live region gives the normal debounced total, for example "Total $200. Build your own (à la carte)." There is no extra message.
- When Build your own is chosen, the forced start announcement is "Total $0. Build your own (à la carte)."

**Labelling.**
- The accessible name is the legend, "Rental length".
- `aria-valuetext` comes from a pure helper exported by builder.js, `hoursValueText(P, data, state)`:
  - If `state.hours` is null, it returns "Not chosen yet".
  - Otherwise it returns `state.hours + " hours, " + priceText`. `priceText` is `P.optionPrice(data, state, 'hours', state.hours)`, with "Included" lower-cased to "included".
  - Examples: "4 hours, +$90" (Ready-Set-Booth 4h), "2 hours, included", "4 hours, $345" (Build your own), "2 hours, −$55" (Gold).
- The visible value line repeats the same information. It is `aria-hidden` because the valuetext already carries it.

**Live delta:** the value line and valuetext update on every `input` event while dragging. The total panel updates on the same render. The live region keeps its existing 400ms debounce.

**Ticks:**
- There is one visible label per hour, aligned under the thumb positions: flex `space-between`, with inline padding equal to half the native thumb width. Verify alignment within ±4px at 320, 390 and 1366.
- Each tick is a pointer shortcut. Clicking one sets the slider value, sets `hoursChosen`, and runs the same handler as `input`.
- Each tick has a hit area of at least 44x44px.
- Ticks are not focusable. That is acceptable because the slider is fully keyboard-operable.
- They also give iOS Safari, where tapping the track does not move the thumb, a way to jump to a value.

**Styling:** `.hours-slider__input { width:100%; min-height:44px; accent-color: var(--color-blue-dark); }`. Do not restyle the native thumb.

**Keyboard:** native only, with no custom key handlers except the `keyup` that sets `hoursChosen`:
- Left/Down: −1h
- Right/Up: +1h
- Home: 2h
- End: 6h
- PageUp/PageDown: the browser's native step
- Tab: leaves the slider.

Enter does not submit, because form submit is already prevented.

**Other rules:**
- `writeBack` sets `slider.value` only when it differs from `state.hours` (or from `min` when hours is null), so it never fights a drag.
- Swipe: the `pointerdown` handler ignores targets inside `.hours-slider`, so dragging the slider never changes step.

### CR3-10. Step 3: backdrop picker and stage

**Picker markup:**

```html
<div class="builder-options backdrop-own">{option own: label.builder-option[data-option="backdrop:own"], lead span.swatch[data-swatch="own"], name, price}</div>
<!-- one per level in data.levels -->
<div class="backdrop-tier" data-level="bronze" role="group" aria-labelledby="backdrop-tier-bronze">
  <p class="builder-group backdrop-tier__title" id="backdrop-tier-bronze">Bronze <span class="backdrop-tier__note" data-tier-note hidden></span></p>
  <div class="backdrop-grid">
    <label class="builder-option builder-option--thumb" data-option="backdrop:gold-foil">
      <input type="radio" name="backdrop" value="gold-foil" id="opt-backdrop-gold-foil">
      <span class="backdrop-thumb">{pictures["backdrop-thumb-gold-foil"]}</span>
      <span class="builder-option__body"><span class="builder-option__name">Gold Foil</span><span class="builder-option__price" data-price>+$100</span></span>
    </label>
    …
  </div>
</div>
```

- Tier titles are "Bronze", "Silver", "Gold" and "Platinum" (the level with an initial capital). Tiers appear in `levels` order, and backdrops appear in BUILDER order within each tier.
- Remove the per-option badge (`data-badge`).
- The per-option price text comes from `optionPrice`: "Included", "+$100", or "Free" for `own`.
- Tier note: if a start is chosen and the tier's first backdrop is `backdropIncluded`, it reads "Included in <Label>" for a preset or "Included with <Label>" for Instant Book, and is shown. Otherwise it is hidden and empty.
- Thumbnail CSS:
  - `.backdrop-grid { display:grid; gap:.5rem; grid-template-columns: repeat(auto-fill, minmax(6.5rem, 1fr)); }`
  - `.builder-option--thumb`: a column layout with padding .4rem
  - `.backdrop-thumb img`: `display:block; width:100%; height:auto; aspect-ratio:1; object-fit:contain; background: var(--color-white); border-radius:8px`. Thumbnails show the whole photo, banner included.
  - The checked and focus styles are the existing `.builder-option` rules.

**Stage markup.** The stage is a square frame with the caption below it, so the caption never covers the photo's own name banner.

```html
<div class="stage">
  <div class="stage__frame">
    <div class="stage__backdrop" data-swatch="none" aria-hidden="true"></div>
    <div class="stage__photo" data-backdrop="<id>" hidden>{pictures["backdrop-stage-<id>"]}</div>   <!-- x24, BUILDER order -->
    {pictures["builder-stage"]}
  </div>
  <p class="stage__caption" hidden></p>
</div>
```

**Stage composition.** The photos are whole mock-ups, 1:1 or 1629x1500. In them, the printed panel spans about 19%–92% of the image height and is roughly centred. The booth stands centred in front of the panel's lower part, at about 75–80% of the panel's height, so it reads at a believable scale.
- `.stage { display:block; }`. Remove the old `min-height`, padding and grid.
- `.stage__frame { position:relative; overflow:hidden; aspect-ratio: 1 / 1; width:100%; max-width:22.5rem; margin-inline:auto; border-radius: var(--radius); box-shadow: var(--shadow); background: var(--color-white); }`. At 900px and above: `max-width:none` (it fills the stage column, about 365–502px).
- `.stage__backdrop { position:absolute; inset:0; }`. Keep only `[data-swatch="own"]` (cream with a dashed ink-muted border) and `[data-swatch="none"]` (cream).
- `.stage__photo { position:absolute; inset:0; z-index:1; }`, `.stage__photo picture, .stage__photo img { display:block; width:100%; height:100%; }`, `.stage__photo img { object-fit:contain; object-position:center; }`. The whole photo is visible: no crop, at most 4% white bands above and below the 1629x1500 mock-ups.
- `.stage__photo.is-leaving { z-index:2; animation: stage-fade .3s ease forwards; }`.
- Booth: `.stage__frame > picture { position:absolute; z-index:3; left:50%; bottom:6%; height:56%; transform:translateX(-50%); display:flex; align-items:flex-end; justify-content:center; }`.
  - `.stage__booth { display:block; height:100%; width:auto; max-width:none; max-height:12rem; filter: drop-shadow(0 6px 10px rgba(22, 24, 29, .3)); }`.
  - At 900px and above: `.stage__booth { max-height:18rem; }`.
  - Those are the Review-fix A caps, so the 116x576 source is never upscaled at DPR 2. The booth `sizes` value stays `(min-width: 900px) 58px, 39px`.
- `.stage__caption`: in normal flow under the frame, `display:block; width:max-content; max-width:100%; margin:.6rem auto 0;`. It keeps the white pill styling and loses absolute positioning.
- The mobile sticky total and the desktop sticky stage column are unchanged.

**Composition check (browser, required).** At 390 and 1366, with at least one photo of each mock-up type: a 1629x1500 spotlight photo (for example Gold Foil), a 1280 white-brick/wood-floor photo (for example Elegant Lights & Greenery) and a 1280 spotlight photo (Luxury Marble Swirl):
- the booth is horizontally centred on the panel
- its top is below the panel's top edge
- its base is at or just below the panel's bottom edge (within 3% of frame height)
- it does not cover the photo's name banner.

Record screenshots. If these cannot all hold with one `bottom`/`height` pair, STOP and report the measurements; do not add per-photo positioning.

**`renderStage`:**
- A backdrop with a photo: unhide its `.stage__photo`. If another photo was visible and motion is allowed, give that one `is-leaving` and hide it after 320ms. Otherwise hide it at once. Set `data-swatch="none"`.
- `own`: hide all photos and set `data-swatch="own"`.
- No backdrop: hide all photos and set `data-swatch="none"`.
- The caption is unchanged: the label, or `backdrop_labels` for YOUR Booth.
- Under reduced motion there is no animation.
- Remove the old cloned-div crossfade.

### CR3-11. Steps 4–7

- **4 `capture`, legend "Capture Types":**
  - Hint `p#builder-photo-hint`: "Choose at least 1. 1–2 capture types are free; 3 or 4 add $100." Build every number from data.
  - Then the 4 `name=photo` checkboxes, unchanged.
  - The filters switch is no longer here.
- **5 `guest-photos`, legend "Guest Photos":**
  - 4 `name=overlay` radios in `overlays` order.
  - JS hides and disables the ones not in `overlayChoices`, and applies `overlay_labels`.
  - Price text as before: "Free", "+$50" or "Included".
- **6 `extras`, legend "Gallery & extras":**
  - First the existing filters switch block (`role="switch"`, "All 6 filters", "+$120").
  - Then the extras checkboxes.
  - Then the static "Receive photos by email or text: included with every booth" line.
- **7 `summary`:** unchanged. Lines follow the CR3-5 order and labels.

### CR3-12. `builder.js`

- `IDS = ['start','hours','backdrop','capture','guest-photos','extras','summary']`.
- `NEED`:
  - start: "Choose a starting point to continue."
  - hours: "Use the slider to choose a rental length to continue."
  - backdrop: "Choose a backdrop to continue." Under Build your own, `needText` still returns "Choose a backdrop, or No backdrop, to continue."
  - capture: "Choose at least one capture type to continue."
  - guest-photos: "Choose a Guest Photos option to continue."
- Export the existing helpers plus `hoursValueText` under node.
- Listen for `input` on the form as well as `change`. When `e.target` is the range, update state and render.
- Card toggle and card click: as in CR3-8.
- Slider flag, untouched state, ticks and swipe exclusion: as in CR3-9.
- Stage: as in CR3-10.
- Tier notes: as in CR3-10.
- `renderOptions` no longer handles start options or hours radios.
- Everything else from §6 and Review-fix C still applies: the live region, reset, `goTo`, the copy fallback and reduced motion. That includes no `localStorage`, no URL state and no network calls.

### CR3-13. CSS (`styles.css`)

- **Remove:**
  - `--color-chroma`
  - `[data-swatch="placeholder-*"]` and `[data-swatch="green-screen"]`
  - `.builder-option__badge`
  - `.builder-option__ribbon`
  - all `.price-table*` rules
  - the two `#build[data-builder]` display rules
  - the old `.stage` grid, padding and `min-height` rules and the `.stage picture` rule (replaced by CR3-10).
- **Add** the rules from CR3-8, CR3-9 and CR3-10.
- Extend the reduced-motion block to cover `.stage__photo`.
- **Step bar:** labels may wrap to two lines at all widths of 900px and above (`white-space: normal; line-height: 1.15`), with buttons still at least 44px high. No clipping and no ellipsis. Keep the 4 + 3 grid at 900–1199 and one row from 1200. Verify at 900, 1024, 1199, 1200 and 1366. If one row cannot fit at 1200 even with wrapping, STOP and report with a screenshot.
- Use only the existing vars.

### CR3-14. Budgets (new values)

| Item | Budget |
|---|---|
| `IMAGE_BUDGET_BYTES` (all of `site/assets/img`) | 16 MiB (`16 * 1024 * 1024`) (CR3-19 B) |
| New `BACKDROP_IMAGE_BUDGET_BYTES` (all `backdrop-*` files) | 12 MiB (CR3-19 B) |
| New `BACKDROP_THUMB_MAX_BYTES` (each `backdrop-*-160.*` and `backdrop-*-320.*`) | 40 KiB |
| Every image file | < `MAX_IMAGE_FILE_BYTES` (400 KiB, unchanged) |
| Inline `#builder-data` | ≤ 8,192 B |
| `pricing.js` + `builder.js` | ≤ 28,672 B (CR3-19 B) |
| Builder CSS block (`/* Builder */`…`/* Motion */`) | ≤ 12,288 B (CR3-19 B) |

If any budget is exceeded, STOP and report the measured sizes in changes.md. Do not lower quality, drop widths or minify without approval.

Network checks (browser, CR3-17):
- 0 backdrop requests before a start is chosen
- 1 stage image after choosing a preset
- at most 24 thumbnail requests, and no 640 or 960 files, on reaching step 3.

### CR3-15. Tests

**`tests/js/pricing.test.cjs`:**
- Use helpers that read ids from `data`:
  - `idsOf(level)`: backdrop ids with that level, in data order
  - `first(level)`: the first id of that level.
- `BASE.backdrop = 'antique-white-wood'`.
- Prices stay hard-coded.

Cases 1, 3, 4, 5, 8–12 and 17 keep their expected values. Case 2's `st('custom').hours` stays `null`. Cases that change:

- **Case 6 (levels)**, for every id in the levels listed:

  | Start | Backdrops | Result |
  |---|---|---|
  | Silver | bronze + silver ids | package 600 |
  | Silver | gold + platinum ids | custom 665 |
  | Bronze | silver ids | custom 445 |
  | Gold | gold ids | package 800 |
  | Gold | platinum ids other than Green Screen | custom 890 |
  | Platinum | every priced id | package 1000 |

- **Case 7 (Green Screen):** unchanged: 890 / 1000 / 445 / 665.
- **Case 10 (overlay):** unchanged: standard 300, none 300, custom 350.
- **Case 13 (Build your own completeness):**
  - `startState('custom')`: `overlay === 'standard'`, `hours === null`.
  - `missing` = `["hours","backdrop","capture"]`, and the total is 0.
  - Choosing only hours 3 gives a running total of 300.
  - Full choice with 0 photos: `missing` = `["capture"]`.
  - Full choice with 1 photo, filters off and no extras: `missing` = `[]`.
  - Gold with no photos: `missing` = `["capture"]`.
  - Custom with overlay set to null by hand: `missing` includes `"guest-photos"`.
- **Case 14 (Ready-Set-Booth):**
  - every bronze id → 250
  - every silver, gold and platinum id → 350
  - other rows unchanged.
- **Case 15 (YOUR Booth):**
  - `overlayChoices('your-booth')` deep-equals `["standard","custom","own"]`.
  - overlay standard → 150; custom → 200.
  - `normalize` with overlay `none` → null, and `missing` includes `guest-photos`.
  - every priced backdrop → 250.
- **Case 16:** unchanged.
- **Cases 18–20:** loop over `data.backdrops` instead of fixed lists.
  - The case 19 Ready-Set-Booth included set is `idsOf('bronze')`.
  - YOUR Booth's overlays are `['standard','custom','own']`.
  - The case 20 level map is built from `data.levels`.
- **Case 21b:** set every silver backdrop's level to `gold`, then expect Silver + `first('gold')` to be custom, and `backdropIncluded(d,'gold', <a former silver id>)` to be true.
- **Case 22:** update the YOUR Booth overlays.
- **Case 24:** use `missing` includes `'capture'`.

New cases:
- **25.** Counts and order:
  - `data.backdrops.length === 25`.
  - Per level: bronze 4, silver 6, gold 7, platinum 7.
  - `idsOf('bronze')` deep-equals `["antique-white-wood","elegant-lights-and-greenery","gold-foil","red-rose-wall"]`.
  - `idsOf('silver')` deep-equals `["barn-door","earth-tone-portrait","emerald-watercolor","hedge","light-rock-wall","old-brick-wall"]`.
  - `idsOf('gold')` deep-equals `["blue-lights","color-smoke","floating-lights","gold-light-bokeh","luxury-marble-swirl","red-walkway","sweet-dream-bokeh"]`.
  - `idsOf('platinum')` deep-equals `["an-antique-love","autumn-balloon-arch","bohemian-wedding","firefly-wedding-arch","royal-blue-and-floral","wedding-courtyard","green-screen"]`.
  - Every preset's and Ready-Set-Booth's `startState().backdrop === 'antique-white-wood'`.
- **26.** Labels: `overlayLabel` gives:
  - `('custom','standard')`: "Standard Template"
  - `('custom','custom')`: "Custom Photo Template"
  - `('custom','none')`: "None"
  - `('your-booth','own')`: "You Provide"
  - `('ready-set-booth','standard')`: "Standard Template (name on photo)".

  Gold and Platinum `startState().overlay === 'custom'`. Bronze, Silver and Ready-Set-Booth have `'standard'`, and YOUR Booth has `'own'`.
- **27.** Quote order:
  - The line keys for pristine Gold are `["base","hours","backdrop","photo","overlay","filters","extra-live_gallery","extra-slideshow","extra-screens","extra-virtual_props","always-0"]`.
  - For Gold at 5h, the lines include "Capture Types – Photo, GIF, Boomerang, Video" and "Guest Photos – Custom Photo Template". `summaryText` contains both.
- **28.** `optionPrice` for hours, using the CR3-5 examples:
  - Gold: 2, 3, 4, 5, 6
  - Bronze: 2, 3, 5
  - Gold + wedding-courtyard: 5
  - Ready-Set-Booth: 2, 4, 6 → "Included", "+$90", "+$180"
  - custom: 4 → "$345".

**`tests/js/builder.test.cjs`:**
- `IDS` equals the CR3-12 list.
- `allowedIndex(['hours','backdrop','capture']) === 1`, `(['capture']) === 3`, `(['guest-photos']) === 4`, `([]) === 6`.
- `needText` for hours, capture and guest-photos returns the CR3-12 texts.
- `liveText(quote('custom'))` is "Total $0. Build your own (à la carte)."
- `hoursValueText` returns:
  - Ready-Set-Booth 4h: "4 hours, +$90"
  - Ready-Set-Booth 2h: "2 hours, included"
  - custom 4h: "4 hours, $345"
  - Gold 2h: "2 hours, −$55"
  - custom with null hours: "Not chosen yet".

**`tests/test_builder.py`** (replace or update the tests named):
- `STEP_ORDER = ["start","hours","backdrop","capture","guest-photos","extras","summary"]`.
- In `test_step_bar_layout_rules`, the labels are `["Start","Hours","Backdrop","Capture Types","Guest Photos","Extras","Summary"]`.
- Every legend has `id="step-<id>-legend"`.
- `test_builder_data_roundtrip`: ≤ 8192.
- `test_validate_rejects` mutation list:
  - Bronze state backdrop becomes the first gold-level id from the data.
  - The "non-zero price on level None" mutation targets the `own` entry by id, not by index.
  - `custom_start` overlay `"own"` is rejected.
  - `custom_start` `hours=3` is rejected (kept).
  - YOUR Booth state overlay `"none"` is rejected (instead of `"standard"`).
  - A backdrop id of `"Bad Id"` is rejected.
  - Keep the rest.
- `test_backdrop_level_must_be_used_by_a_backdrop`: move every silver backdrop to gold, expecting "silver". Keep the second half.
- **Replace `test_build_section_shown_by_css_for_js_only`:**
  - `#build` has no `hidden`.
  - The CSS has no `#build[data-builder]` display rule.
  - The CSS has the `html:not(.js) .js-only` rule with `display: none`.
  - `.builder__stage`, the step `nav`, `.builder__progress`, `.builder__nav`, `.start-custom` and the step-1 legend carry `js-only`.
  - No element with id `packages`, `instant-book` or `a-la-carte` exists.
  - `builder.js` does not contain `root.hidden`.
- **`test_no_prechecked_inputs_and_unique_ids`:**
  - Input names are unchanged.
  - There is exactly one `input[name=hours]`, with `type=range`, `min=2`, `max=6`, `step=1`, `aria-labelledby="step-hours-legend"` and a non-empty `aria-valuetext`.
  - `input[name=filters]` is inside `#step-extras`.
  - The 4 `input[name=photo]` are inside `#step-capture`.
  - The `input[name=overlay]` are inside `#step-guest-photos`, and their names read "Standard Template", "Custom Photo Template", "None" and "You Provide".
  - There are 5 tick labels.
- **Replace `test_backdrop_options`:**
  - 25 `input[name=backdrop]`, with exactly one `own`, named "No backdrop (I'll provide my own)".
  - `.backdrop-tier[data-level]` order equals `config.BACKDROP_LEVELS`, and the titles read "Bronze", "Silver", "Gold" and "Platinum".
  - Each tier's option ids, in order, equal the CR3-2.5 table, so `green-screen` is the last item in the Platinum tier.
  - The option names equal the display names in CR3-2.5.
  - Each priced option contains `img.backdrop-thumb__img` with `alt=""` and `loading="lazy"`.
  - No "(placeholder)" anywhere in the page.
  - `data-swatch` values are only `own` and `none`.
- **New `test_stage_photos`:**
  - There are 24 `.stage__photo[data-backdrop]` inside `.stage__frame`, all `hidden`, in BUILDER order.
  - Each `img` is `loading="lazy"`, with alt equal to `config.BACKDROP_PHOTOS[id]["alt"]`.
  - The booth img is still `loading="eager"`.
  - `.stage__caption` is a child of `.stage`, not of `.stage__frame`.
- **New `test_backdrop_sources`:**
  - Every BUILDER backdrop with a level has a `BACKDROP_PHOTOS` entry and an `IMAGES["backdrop-<id>"]` whose source file exists, with `crop is None`. `own` has neither.
  - `content/vendor/backdrops/SOURCE.md` exists and contains "permission to publish". Every file's sha256 matches its row in SOURCE.md (parse the table), and there are 24 rows.
- **New `test_backdrop_image_budgets`:**
  - The sum of `backdrop-*` files is ≤ `BACKDROP_IMAGE_BUDGET_BYTES`.
  - Every `-160` and `-320` file is ≤ `BACKDROP_THUMB_MAX_BYTES`.
- **Replace `test_start_options_and_ribbon`:**
  - The start values are in the order `custom, bronze, silver, gold, platinum, ready-set-booth, your-booth`.
  - `#step-start .price-card__ribbon` text equals `FEATURED_LABEL` and sits in the Gold card.
  - No `a[href="#packages"]`.
  - No `[data-reveal]` in `#build`.
- **New `test_cards_in_step_one`:**
  - The 6 `article.price-card[data-package]` are all inside `#step-start`. Each contains its `input[name=start]`, and `label[for]` matches the input id.
  - `.start-card__toggle[aria-expanded="false"]`'s `aria-controls` points to an existing `.start-card__details` that contains the full `ul.feature-list`.
  - "Every booth includes photos delivered by email or text." is inside `#step-start`.
- **`test_cards` updated:**
  - prices unchanged
  - Bronze contains "Choice of 4 Bronze Level Backdrops" and "Standard Template"
  - Silver contains "Standard Template", and its last nested list contains "All 6 Filters"
  - Gold contains "Choice of Gold or Below Level Backdrop", "Custom Photo Template" and "(Smart TV must be Available)"
  - Platinum contains "Custom Photo Template"
  - Ready-Set-Booth contains "Choice of any Bronze Level Backdrop" and "Standard Template (name on photo)"
  - YOUR Booth contains "Your own photo template"
  - every card with a capture list has an item starting "Capture Types:"
  - no "Choice of 2" and no "Choice Between 2" in the page.
- **Delete `test_alacarte_table`.** Add an assertion that there is no `table.price-table` and no "À la carte prices" heading on the page.
- **`test_faq_updates`:**
  - add "photo template" and "What capture types are there?"
  - keep "2 to 6 hours", "$45 per extra hour", "adds $100" and "Use the builder above".
- **New `test_renamed_wording`:** the visible text of the whole /pricing/ page (`soup.get_text()`) contains no "overlay" and no "photo option" (both case-insensitive).
- **`test_stage_image_is_never_upscaled_and_sizes_match`:** read the caps from `max-height` instead of `height`:
  - mobile `_decls(block, ".stage__booth")["max-height"]`
  - desktop `min-width: 900px\) \{.*?\.stage__booth \{ max-height: ([\d.]+rem)`.

  The values must still be (12, 18), and the remaining assertions are unchanged.
- **`test_pricerange_and_budget`:**
  - the CSS block is ≤ 12288 (CR3-19 B); JS ≤ 28672
  - remove the `--color-chroma` assertion and keep `[hidden]`
  - assert `"--color-chroma" not in css`.

**Other test files:**
- **`test_build.py::test_images_have_alt_and_dims`:** the empty-alt exemption becomes `tier-badge` or `backdrop-thumb__img`.
- **`test_build.py::test_image_budget`:** unchanged code; it uses the new `IMAGE_BUDGET_BYTES`.
- **`test_build.py::test_pricing_facts`:** unchanged; it must still pass (the Bronze nested list is Photo, GIF).
- **`test_site_extra.py::test_booking_cta_counts`:** pricing stays `(4, 5)`, and must pass as is.
- **`test_site_extra.py::test_prices_match_content_snapshot`:** unchanged (6 `article[data-package]`).

All tests must pass on a fresh build and on the committed `site/`, and two builds must be byte-identical.

### CR3-16. README and changes.md

**README "Pricing builder":**
- Replace the swatch paragraph. Backdrops are real photos, used whole. To add or move one:
  - edit its `{id, label, price, level}` in `BUILDER["backdrops"]`
  - add a `BACKDROP_PHOTOS` entry (`file`, `alt`)
  - put the original in `content/vendor/backdrops/`
  - add its row to `SOURCE.md`.
- Tiers are cumulative.
- There is no à la carte table any more; the builder shows the prices.
- Give the new budgets.
- `content/vendor/` now also holds the owner's backdrop photos, with the owner's publishing permission recorded in `content/vendor/backdrops/SOURCE.md`.

**`.pipeline/changes.md`:** append a "Change request 3" section with:
- files changed
- the per-file verification from 2.3
- the stage composition check and screenshots (CR3-10)
- derivative counts and sizes against every CR3-14 budget
- JS, CSS and builder-data sizes
- test results
- any deviation.

### CR3-17. Browser verification

Run headless Chrome with a temporary profile at 1366x900 and 390x844 (touch). Submit nothing.

- **No-JS:**
  - all 6 cards shown in full, with the ribbon and the new wording
  - no radios, toggles, stage, step bar or Next
  - CTAs work
  - no "Build your own" option.
- **JS mobile:**
  - lists collapsed, and the toggle works and announces `aria-expanded`
  - choosing a card by tap, by Space on its radio, and by the title label
  - tapping the CTA or toggle does not select.
- **Slider:**
  - Build your own: total "$0", value line "Not chosen yet", dimmed thumb, Next disabled with the hours message, valuetext "Not chosen yet"
  - each of these makes hours chosen at the right value: a tap on the track at 2, a tick tap, a drag, and an arrow key; then Next enables and the total becomes the hours price
  - Gold starts at 4 and Ready-Set-Booth at 2, both chosen
  - valuetext and the visible line match; the total updates live while dragging
  - Gold 5h → $935, then back to 4h → $800 package
  - dragging the slider never swipes the step
  - switching from Gold back to Build your own returns to the untouched state.
- **Backdrops:**
  - the network checks in CR3-14
  - the CR3-10 composition check at both sizes
  - the stage photo appears behind the booth with a crossfade, or instantly under reduced motion
  - `own` shows the dashed panel
  - tier notes are correct for Bronze, Gold, Ready-Set-Booth and YOUR Booth
  - Gold + a Platinum backdrop → $890 custom.
- **Order and Guest Photos:**
  - the step order reads 1–7 as in O6
  - the filters switch is in step 6
  - Guest Photos defaults per O6
  - YOUR Booth shows Standard Template, Custom Photo Template and You Provide.
- **Layout:**
  - the step bar at 900, 1024, 1199, 1200 and 1366 shows no clipping
  - CLS is 0 at 1366 and 390, with JS on and off.

### CR3-18. Owner decision on the booth and the printed name banner (added after the CR3 live check)

The live check found that the booth's base covers the first letters of the printed name banner on 9 of the 1629x1500 mock-ups. Owner decision:
- The booth stays exactly where it is (same `bottom`/`height` pair, no per-photo positioning).
- The printed name banner becomes the **top layer**: it is drawn in front of the booth's base. The original photos are never edited.
- Implementation: each backdrop whose banner runs along the bottom has `"banner": [x0, y0, x1, y1]` in `BUILDER["backdrops"]` (percent of the photo; the white banner shape plus its text), or `null` when the banner is at the top left and never meets the booth. `validate_builder` requires 0..100, x0 < x1, y0 < y1, and `null` for `own`.
- The pipeline cuts a banner derivative (`backdrop-banner-<id>-<crop width>.jpg|webp`) from the same photo: it resizes the whole photo to each stage width exactly as for the stage derivative, then crops the integer-pixel box.
- The stage renders it server-side as `.stage__banner`, positioned in % from the box inside `.stage__art` (the photo's own box), above the booth by z-index (photo 1, booth 3, banner 4; `.stage__frame` isolates). No JS change.
- Budgets are unchanged (banner files count toward the `backdrop-*` and total image budgets). Backdrop photos are still not requested before a start is chosen.

**CR3-18 addendum (tester finding, fixed).** The banner box is a rectangle but the banner has a slanted (45-degree) left edge, so the box also held plain floor pixels left of that edge. On Old Brick Wall and Blue Lights (x0 = 43.5, under the booth) those floor pixels were drawn above the booth's base disc and cut it off. Each banner layer is now clipped to the real shape: `_BANNER_CLIPS[id]` in `config.py` (next to `_BANNERS`) holds a CSS `polygon(<bottom-left x>% 100%, <top-left x>% 0, 100% 0, 100% 100%)` in % of the box, measured from the originals; `BUILDER["backdrops"][i]["banner_clip"]` carries it (null exactly when `banner` is null; `validate_builder` checks this) and `render.py` appends `clip-path:<polygon>` to the layer's inline style. No CSS change (the builder CSS budget was 10,240 B here; see CR3-19 B). `#builder-data` grows to 6,992 B (budget 8,192 B). The booth position is unchanged.

### CR3-19. Owner decisions after the CR3 review (these are requirements)

**A. Lazy backdrop images.** Hidden backdrop images must load only when needed, so a no-JS visitor downloads zero backdrop bytes (this replaces the earlier "not fixed" no-JS finding).
- `render.py` renders each of the 24 stage photos (with its banner layer) and each of the 24 thumbnails inside a `<template>` element (`.stage__photo > template > .stage__art`, `.backdrop-thumb > template > picture`). Nothing inside a template is requested.
- `builder.js` clones the stage template into its `.stage__photo` the first time that backdrop is shown, and clones all thumbnail templates on the first visit to step 3 (before the step is unhidden, so there is no layout shift). Thumbnails keep `loading="lazy"`, so below-the-fold ones still wait. Stage photos and banners are `loading="eager"` because they are only cloned when needed.
- JS visitors see no visual change. First load: 6 images, 0 backdrops. Choosing a start loads just the stage photo plus its banner. CLS stays 0 at 390; at 1366 it may only be the known web-font swap.
- Banner timing: the banner layer stays `visibility: hidden` until its photo has loaded (`.stage__art.is-ready`, set by `builder.js` on the photo's load event or at once if it is already complete), so the banner never shows before its photo.
- Acceptance: the measured no-JS backdrop bytes are 0.

**B. New budgets** (supersede CR3-14 and earlier): `pricing.js` + `builder.js` 28,672 B; builder CSS block 12,288 B; `#builder-data` stays 8,192 B; all `backdrop-*` images 12 MiB; all images 16 MiB. The per-file limits are unchanged.

**C. Hardening (review findings).**
- Config: `NO_BANNER_IDS` lists the photos whose banner is at the top left. `BANNER_BOXES` and `BANNER_CLIPS` (renamed from `_BANNERS` / `_BANNER_CLIPS`) cover every other photo. `pricing.validate_backdrop_photos` (called by the build) fails when a key is not a `BACKDROP_PHOTOS` id, when the boxes and clips differ, when a photo is in both lists, or in neither.
- `validate_builder`: `banner_clip` must be `polygon(...)` of three or more `x% y%` pairs, each within 0..100; a banner must end at the bottom-right corner (x1 = y1 = 100), because the clip polygon's right-hand corners and the CSS assume it.
- Every `BACKDROP_PHOTOS` source must have width >= height (test).
- The build deletes any file in `assets/img` that it did not write this run (orphans from removed ids or changed crop widths). Derivatives with a crop or box carry a stamp of it in the file (JPEG comment, WebP XMP, PNG text), so a changed box or crop regenerates them even when the source mtime is older.

**D. Approved deviations from this spec.**
- Slider: the added `pointerup` listener on the range input (touch taps on the thumb fire no click or input in Chrome). Owner-approved.
- Stage layout: `.stage__photo` is a flex container with `height: auto` photos (`.stage__art` is the photo's own box) instead of a fixed-size cover image, so banner percentages map to the photo. Owner-approved.

---

## Change request 4: builder refinements

> **This section supersedes every earlier section where they conflict**: owner rules, planner decisions, §1–§12, Review-fix requirements and Change request 3 (including CR3-18 and CR3-19). Everything earlier that it does not contradict still applies, including CR3-18 (banner layer) and CR3-19 A–D (lazy templates, budgets, hardening, approved deviations).

Baseline: branch `feature/package-builder` at `bbd4d7c`, clean tree. The current code is the reference for every "unchanged" below.

### Open questions

None. Items 1–4 are owner decisions. Where the owner asked the planner to choose (where the tier rule lives, how the CTAs are hidden, the Extras grid and its keyboard order, wording), the choice and the reason are given below and marked **(P)**.

### CR4-0. Owner decisions (requirements)

- **O1. Card CTAs.** Remove the "Free Consultation" (4 package cards) and "Book Now" (2 Instant Book cards) buttons from the step-1 cards when JS is on. Keep them on the cards when JS is off. The header "Book Now", the Summary step's "Book Now", the CTA band's "Free Consultation" and the FAQ's "Book a free consultation" link stay. Every remaining Book Now / Free Consultation link still goes to `/get-in-touch/#book` with no `target`.
- **O2. Extras layout.** Every Extras option (the filters switch and all 5 extras) sits in two equal columns on tablet and desktop and in one column on narrow phones, with equal widths, aligned edges and aligned rows even when text wraps. Focus rings, 44px or larger touch targets and a sensible keyboard order are kept.
- **O3. Backdrop tier limit.** For a package start, the Backdrop step shows only the backdrops at or below that package's tier:
  - Bronze: the 4 Bronze backdrops.
  - Silver: Bronze + Silver (10).
  - Gold: Bronze + Silver + Gold (17).
  - Platinum: all 24, including Green Screen.

  Higher-tier backdrops are hidden (not greyed out), so a package can no longer add one for $100. Tier headings with no visible backdrops are hidden too. Build your own still shows all 24 plus "No backdrop". Ready-Set-Booth and YOUR Booth are unchanged: all 24 backdrops, +$100 for any backdrop that is not included, and YOUR Booth keeps "You provide the backdrop".
- **O4. Tests** as listed in CR4-6.

### CR4-1. Earlier text that is superseded

- **D4:** "A backdrop above the level is a change" no longer applies. Such a backdrop is not offered to a package (CR4-4). A changed package ("Custom build: based on <package>") can now only come from hours, capture types, Guest Photos, filters or extras.
- **§6 step-3 row and CR3-10:** the hiding mechanism is unchanged (options not in `backdropChoices` are `hidden` and `disabled`). What changes is `backdropChoices` for presets (CR4-4), and whole tiers are now hidden as well (CR4-4.3).
- **CR3-5 example** "Gold + `wedding-courtyard`: 5 → '+$45'" is replaced by "Gold with filters off: 5 → '+$45'" (CR4-6.1, case 28).
- **CR3-8:**
  - "The CTAs stay, so the booking-CTA counts on /pricing/ stay at (4 Book Now, 5 Free Consultation)" is replaced by CR4-2. The counts are now 4/5 without JS and 2/1 with JS.
  - "Keyboard: … Tab moves to the toggle and the CTA" now reads "Tab moves to the toggle (shown with JS below 900px)". With JS there is no CTA in the cards.
  - "Card click: if the target is not inside `a, button, input, label` …": the code stays as it is. With JS on there is no visible card link, so in practice the exclusion now protects only the toggle, the radio and the title label.
  - The no-JS list ("all 6 cards in full, with ribbon, badges, every feature line and the CTAs") is unchanged and still true.
- **CR3-11, step 6:** the filters switch and the extras now share one container (CR4-3). The order is unchanged: filters first, then the extras, then the static "Receive photos by email or text" line.
- **CR3-15:** "`test_site_extra.py::test_booking_cta_counts`: pricing stays `(4, 5)`" is replaced by CR4-6.4. Cases 6, 7, 20, 21, 21b, 28 and 31 of `pricing.test.cjs` change as in CR4-6.1.
- **CR3-17:**
  - "JS mobile: tapping the CTA or toggle does not select" becomes "tapping the toggle does not select; no CTA is shown".
  - "Backdrops: Gold + a Platinum backdrop → $890 custom" becomes "Gold shows no Platinum tier and no Platinum backdrop".
- **CR3-19 A:** "clones all thumbnail templates on the first visit to step 3" becomes "clones the thumbnail templates of the visible options each time step 3 is shown" (CR4-4.3). A hidden thumbnail is never cloned, so it is never requested.
- **CR3-7 FAQ "Do you offer a green screen?"**: new answer in CR4-5.

### CR4-2. Card CTAs: hidden with JS, shown without (O1)

**Approach (P).** Keep the single copy of the card markup and hide the CTA with CSS keyed on `html.js`. The `js` class is added in `<head>` before first paint (`base.html`), so there is no layout shift. This is the same mechanism as the existing `html:not(.js) .js-only` rule, inverted.

`display: none` removes the element from rendering. That takes it out of the tab order and out of the accessibility tree, so it is not merely visually hidden. Do not use `.visually-hidden`, `opacity`, `aria-hidden` or `tabindex="-1"` instead.

**`site_build/render.py`:**
- `package_cards_html`: the CTA becomes `<a class="btn btn--secondary start-card__cta" href="{BOOK_HREF}">Free Consultation</a>`.
- `instant_cards_html`: the CTA becomes `<a class="btn btn--primary start-card__cta" href="{BOOK_HREF}">Book Now</a>`.
- Nothing else in the cards changes: same position (last child of the `article`), same text, same href.
- No other element gets `start-card__cta`. The header CTA, `#step-summary a.btn--primary`, the CTA band and the FAQ link stay as they are.

**`site_build/static/css/styles.css`:** in the `/* Builder */` block, directly after the `html:not(.js) .js-only, …` rule (line 233), add:

```css
html.js .start-card__cta { display: none !important; }
```

- `!important` matches the neighbouring no-JS rule and beats `.btn { display: inline-flex }` and `.price-card .btn`.
- No other rule may mention `.start-card__cta`.
- Do not add it to the `html:not(.js)` rule.

**`builder.js`:** no change.

**Accepted edge (no code):** if JS is on but `builder.js` fails to start (for example `CPPricing` is missing), the cards show without CTAs. The header "Book Now" and the CTA band "Free Consultation" are still on the page. Hiding the CTAs only after `builder.js` starts would cause a layout shift, so it is not done.

**Resulting booking-link counts on /pricing/:**

| View | Book Now | Free Consultation | Which links |
|---|---|---|---|
| No JS | 4 | 5 | header, 2 instant cards, Summary (in the static HTML, inside a `hidden` step) / 4 package cards, CTA band |
| JS | 2 | 1 | header, Summary / CTA band |

The FAQ's "Book a free consultation" link is counted separately (`test_faq_consultation_link`) and is unchanged. All other pages are unchanged.

### CR4-3. Extras step layout (O2)

**`site_build/render.py`**, `steps["extras"]`: replace the two `.builder-options` containers with one:

```python
steps["extras"] = (
    '<div class="builder-options builder-options--extras">'
    + option("checkbox", "filters", "on", data["filters"]["label"], _plus(data["filters"]["price"]),
             extra_cls=" builder-option--switch", attrs=' role="switch"')
    + "".join(extra_opt(e) for e in data["extras"])
    + "</div>\n"
    '<p class="builder-included">Receive photos by email or text: included with every booth</p>')
```

This gives 6 options in DOM order: All 6 filters, Live gallery, Live slideshow gallery, Customized screens, Virtual props, Survey mode.

**`site_build/static/css/styles.css`:** directly after the two existing `.builder-options` rules (lines 281–282), add:

```css
.builder-options--extras { align-items: stretch; }
.builder-options--extras > .builder-option { min-width: 0; }
@media (min-width: 640px) { .builder-options--extras { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
```

- **Breakpoint (P):** 640px, the existing tablet breakpoint and the one `.builder-options` already uses. Below 640px the inherited `grid-template-columns: 1fr` gives one column.
- **Equal widths (P):** `minmax(0, 1fr)` rather than `1fr`. A plain `1fr` track has a min-content minimum, so a long label can make one column wider than the other.
- **Aligned rows:** a grid row is as tall as its tallest item, and `align-items: stretch` makes both items in a row fill it. Top and bottom edges therefore line up when a label, price or the slideshow note wraps. Left and right edges line up because they are grid tracks.
- Keep every existing `.builder-option` rule: `min-height: 44px`, the `:has(input:focus-visible)` ring with `z-index: 1`, and the checked and disabled styles.
- Do not change the other steps' `.builder-options` containers.
- **Keyboard order (P): row by row.** This is DOM order, with no `grid-auto-flow` or `order`: Filters → Live gallery, then Slideshow → Screens, then Virtual props → Survey. Why:
  - Tab order equals the visual left-to-right, top-to-bottom reading order (WCAG 1.3.2 and 2.4.3).
  - The sequence is identical in the one-column phone layout.
  - Column-by-column would need `grid-auto-flow: column` with a fixed row count. Then DOM order and visual order would differ, and the layout would break if the number of extras changed.

  Disabled "Included" checkboxes (Instant Book's Live gallery) are skipped by Tab natively, as today.
- **Focus-ring check:** `.builder__viewport` has `overflow: hidden`. In the browser check (CR4-7), confirm that the 3px ring with its 3px offset is fully visible on a left-column and a right-column option at 640, 900 and 1366. If the viewport clips it, STOP and report with a screenshot. Do not change the viewport overflow on your own.

### CR4-4. Backdrop tier limit for packages (O3)

#### CR4-4.1 Where the rule lives (P)

The rule lives in the pricing engine, in `CPPricing.backdropChoices`, and it reads the existing preset key `backdrop_level` from `BUILDER`. No new config key is added. Why:
- `backdrop_level` already means "the highest tier this package includes".
- `validate_builder` already checks that it is a known level, that at least one backdrop uses it, and that the preset's default backdrop is within it. So every package always has at least one choice, and its default is always a choice.
- A second key would duplicate it and could disagree with it.
- Instant Book entries keep `included.backdrop_level`, a different key that `backdropChoices` does not read, so Ready-Set-Booth and YOUR Booth are unaffected.

`backdropChoices` is the single place that decides what each start offers. `normalize`, `builder.js` (hide and disable) and the tests all go through it.

#### CR4-4.2 `site_build/static/js/pricing.js`

Replace `backdropChoices` with:

```js
function backdropChoices(d, id) {
  var p = preset(d, id), top = p ? d.levels.indexOf(p.backdrop_level) : -1;
  return d.backdrops.filter(function (b) {
    if (b.id === 'own') return has(d.own_backdrop_starts, id);
    return !p || d.levels.indexOf(b.level) <= top;
  }).map(function (b) { return b.id; });
}
```

It returns ids in config order. For `custom`, the instant starts and `null`, the result is unchanged.

| Start | `backdropChoices` |
|---|---|
| `bronze` | the 4 bronze ids |
| `silver` | bronze + silver (10) |
| `gold` | bronze + silver + gold (17) |
| `platinum` | all 24 priced ids |
| `custom` | `own` + all 24 |
| `ready-set-booth` | all 24 |
| `your-booth` | `own` + all 24 |

**Rule for an out-of-tier backdrop on a package: ignored, never priced.** `normalize` already sets a backdrop that is not in `backdropChoices` to `null`, so it becomes "not chosen" and `missing` includes `backdrop`. This is the same treatment `own` gets on a package today (case 16).
- `quote`, `isPackagePrice`, `alacarteTotal`, `optionPrice` and `summaryText` are unchanged. As today, they expect a normalized state, and `builder.js` always passes one.
- `isPackagePrice` keeps its `backdropIncluded` check as a guard.
- The limit depends on the start, not on the price mode: a changed Gold (for example 5 hours) still offers only the 17 backdrops.

**`site_build/pricing.py`, `config.py` and `#builder-data`:** no change. The existing checks already guarantee what the rule needs (see CR4-4.1). `pricing.py` has no backdrop-choice logic to mirror.

#### CR4-4.3 `site_build/static/js/builder.js`

1. **New pure helper**, defined beside `hoursValueText` and exported under node in the same `module.exports` object:

   ```js
   /* Levels (in data.levels order) that have at least one backdrop the start offers. */
   function visibleTiers(P, data, start) {
     var ok = P.backdropChoices(data, start);
     return data.levels.filter(function (lv) {
       return data.backdrops.some(function (b) { return b.level === lv && has(ok, b.id); });
     });
   }
   ```

   `has` is currently defined after the node export. Use `ok.indexOf(b.id) !== -1` inside the helper, or move `has` above the export.
2. **`renderOptions`:** in the existing `$$('.backdrop-tier').forEach(...)` loop, also call `show(t, has(tiers, t.getAttribute('data-level')))`, where `tiers = visibleTiers(P, data, st)` is computed once before the loop. This hides the whole tier: its title, its note and its grid. Hiding and disabling each option stays exactly as it is.
3. **Lazy thumbnails, `goTo`:** inside the existing `if (IDS[i] === 'backdrop')`, replace `$$('.backdrop-thumb template').forEach(unpack)` with:

   ```js
   $$('.builder-option--thumb:not([hidden]) .backdrop-thumb template').forEach(unpack);
   ```

   - It runs on every entry to step 3, before the step is unhidden, as today.
   - A thumbnail that is already unpacked has no template left, so it is not touched again.
   - The start can only change on step 1, so the visible set is final when step 3 opens. After switching from Bronze to Platinum, the next entry to step 3 unpacks only the newly visible thumbnails.
   - Hidden thumbnails are never cloned, so they are never requested.
4. **Start switching:** no change. `chooseStart` replaces the whole state with `P.startState(data, id)` (D12) and never carries the old backdrop over. Every preset and Ready-Set-Booth default is `antique-white-wood` (Bronze), which every package offers, and `validate_builder` enforces this for presets.
   - Example: Platinum with Green Screen, then Gold, gives Gold with Antique White Wood at the $800 package price.
   - The stage crossfades from Green Screen to Antique White Wood.
   - The forced live announcement is "Total $800. You save $90 (about 10%) with the Gold package."
5. **Keyboard in the picker:** no new code. Options a start does not offer are `hidden` (`display: none`) and `disabled`, so native radio-group arrow keys skip them. No key handlers are added.
6. **Unchanged:**
   - Tier notes: "Included in <Label>" now appears on every visible tier of a package, because every visible backdrop is included.
   - Stage: only the chosen backdrop is cloned, and it is always one the start offers.
   - Live region: choosing a backdrop within a package changes neither the total nor the mode, so nothing is announced, as today.
   - Summary and "Copy my build": in package mode the backdrop line is "Included". In a changed package it shows the à la carte $100 as part of the à la carte sum, as today.
   - Option price texts: every visible package backdrop reads "Included".

#### CR4-4.4 Markup and no-JS

`render.py` is unchanged for the picker: all 25 backdrop radios, the 4 tiers and the 48 templates stay in the static HTML (CR3-19 A). Without JS, step 3 is `hidden` and nothing is requested.

### CR4-5. Wording

**Cards: verified accurate, no change.**
- Bronze: "Choice of 4 Bronze Level Backdrops" (4 shown).
- Silver: "Choice of Silver or Below Level Backdrop" (10).
- Gold: "Choice of Gold or Below Level Backdrop" (17).
- Platinum: "Choice of Any Level Backdrop (Including Green Screen)" (24).
- Ready-Set-Booth: "Choice of any Bronze Level Backdrop" describes the included choice. Other backdrops stay available at +$100, which is unchanged.
- YOUR Booth: "You provide: Backdrop" is unchanged.

**FAQ "Do you offer a green screen?" (`site_build/templates/pricing.html`).** Replace the answer with exactly:

> `<p>Yes. Green screen is one of our backdrop options. It is included in the Platinum package, and it costs $100 when you build your own or choose it for a Ready-Set-Booth or YOUR Booth.</p>`

Why: the old text, "($100 in a custom build)", now misleads. The builder labels a changed package "Custom build: based on <package>", so the old text reads as if any package could add green screen for $100, which is no longer possible. The new text states only decided facts: $100 à la carte (R1), included in Platinum (O8), and Instant Book unchanged (O3).

**Other text checked; no further change.** A search of templates, config, render, JS and README for "upgrade", "any backdrop", "any level", "$100" and "level backdrop" found no other text implying a package backdrop upgrade. The "Custom builds are 2 to 6 hours" FAQ is about hours only.

**`README.md`, "Pricing builder" subsection:**
- Replace line 89 ("Tiers are cumulative: … every other backdrop is $100.") with:

  > - Tiers are cumulative: Bronze is included in Silver, Silver in Gold, and Gold (plus Green Screen) in Platinum. A package shows only the backdrops at or below its tier (`backdrop_level`; enforced by `backdropChoices` in `pricing.js`), so a package never adds a higher-tier backdrop. Build your own shows all backdrops plus "No backdrop". Ready-Set-Booth includes one Bronze backdrop and YOUR Booth includes none; on either, any other backdrop is $100.
- In line 88, replace "all thumbnails on the first visit to step 3" with "the thumbnails the chosen start shows, each time step 3 is shown; hidden thumbnails are never loaded".

### CR4-6. Tests

Prices and ids stay hard-coded where the existing tests hard-code them. All tests must pass on a fresh build and on the committed `site/`, two builds must be byte-identical, and `site/` must be rebuilt and committed.

#### CR4-6.1 `site_build/tests/js/pricing.test.cjs`

Changed cases:
- **6 (levels).** Rewrite with `idsOf` (defined at the top of the file). For "→ null", assert `st(start, {backdrop: b}).backdrop === null`, `P.missing(data, thatState)` deep-equals `['backdrop']`, and `P.quote(data, thatState).mode !== 'package'`.

  | Start | Backdrops | Result |
  |---|---|---|
  | Silver | bronze + silver ids | package 600 |
  | Silver | gold + platinum ids | → null |
  | Bronze | bronze ids | package 400 |
  | Bronze | silver, gold, platinum ids | → null |
  | Gold | bronze + silver + gold ids | package 800 |
  | Gold | platinum ids (Green Screen included) | → null |
  | Platinum | every priced id | package 1000 |

- **7 (Green Screen):** Platinum + `green-screen` → package 1000. Bronze, Silver and Gold + `green-screen` → null, as in case 6.
- **20:** for each preset and each priced id: if the id is in the preset's cumulative level list, the result is package mode at the preset price; otherwise the normalized backdrop is `null` and `missing` deep-equals `['backdrop']`. Keep the savings-ratio assertions.
- **21:** the backdrop change step becomes `{ backdrop: P.backdropChoices(data, id).slice(-1)[0] }` for every start. That is `red-rose-wall`, `old-brick-wall`, `sweet-dream-bokeh`, then `green-screen` for Platinum, Ready-Set-Booth and YOUR Booth. The rest is unchanged.
- **21b:** keep the mutation (every silver backdrop moved to `gold`). Then assert:
  - `P.backdropChoices(d, 'silver')` deep-equals `idsOf('bronze')`
  - `P.normalize(d, Object.assign(P.startState(d, 'silver'), { backdrop: first('gold') })).backdrop === null`
  - `P.backdropChoices(d, 'gold')` includes the first former silver id
  - `P.backdropIncluded(d, 'gold', <first former silver id>) === true` (kept).
- **28:** replace `h(st('gold', { backdrop: 'wedding-courtyard' }), 5) === '+$45'` with `h(st('gold', { filters: false }), 5) === '+$45'` (770 → 815). The other lines are unchanged.
- **31 (full product):**
  - For the four presets, `bds` becomes the preset's own cumulative list: `LV.slice(0, LV.indexOf(PRE[start][1]) + 1).flatMap((l) => SPEC_TIERS[l])`. `custom`, Ready-Set-Booth and YOUR Booth are unchanged.
  - Replace `assert.ok(n > 2000000)` with `assert.equal(n, 1412160)`. That is custom 432,000 + presets (4 + 10 + 17 + 24) × 14,400 = 792,000 + Ready-Set-Booth 92,160 + YOUR Booth 96,000.
  - After the loop, for every preset and every id in `SPEC_ALL` that is not in its `bds`, assert `P.normalize(data, Object.assign(P.startState(data, start), { backdrop: b })).backdrop === null`.

New cases. Append them at the end of the file, after the `SPEC_TIERS` / `SPEC_ALL` constants they use.
- **33. Exact visible backdrop ids per start.** `P.backdropChoices(data, start)` deep-equals, using the hard-coded `SPEC_TIERS`:

  | Start | Expected |
  |---|---|
  | `bronze` | `SPEC_TIERS.bronze` |
  | `silver` | `SPEC_TIERS.bronze` + `SPEC_TIERS.silver` |
  | `gold` | bronze + silver + gold |
  | `platinum` | `SPEC_ALL` |
  | `custom` | `['own'].concat(SPEC_ALL)` (24 + "No backdrop") |
  | `ready-set-booth` | `SPEC_ALL` |
  | `your-booth` | `['own'].concat(SPEC_ALL)` |

  Also assert lengths 4 / 10 / 17 / 24 / 25 / 24 / 25, and that `'green-screen'` is offered only by `platinum`, `custom`, `ready-set-booth` and `your-booth`.
- **34. Instant Book and Build your own unchanged.**
  - For every id in `SPEC_ALL`: Ready-Set-Booth total is 250 for Bronze ids and 350 otherwise.
  - For every id in `SPEC_ALL`: YOUR Booth total is 250, and `own` gives 150.
  - `P.backdropLabel(data, 'your-booth', 'own') === 'You provide the backdrop'`.
  - For every id in `SPEC_ALL`, `custom` with the case 8–11 base and that backdrop totals 300, and with `own` it totals 200.
- **35. Start switching.**
  - `st('platinum', { backdrop: 'green-screen' })` is package 1000.
  - For every ordered pair (from, to) of the 7 starts, `P.startState(data, to)`:
    - has a backdrop in `P.backdropChoices(data, to)`, or `null` for `custom`
    - deep-equals `P.normalize(data, P.startState(data, to))`, so it is already normalized
    - for presets, gives package mode at the preset price.
  - Carrying the old backdrop over is not the switching rule: `P.normalize(data, Object.assign({}, st('platinum', { backdrop: 'green-screen' }), { start: 'gold' })).backdrop === null`.

Unchanged cases: 1–5, 8–19, 22–27, 29, 30 and 32, plus "option price text".

#### CR4-6.2 `site_build/tests/js/builder.test.cjs`

New test **`visibleTiers`**: `B.visibleTiers(P, data, start)` deep-equals:
- `['bronze']` for `bronze`
- `['bronze','silver']` for `silver`
- `['bronze','silver','gold']` for `gold`
- all four levels for `platinum`, `custom`, `ready-set-booth` and `your-booth`.

#### CR4-6.3 `site_build/tests/test_builder.py`

- **New `test_card_ctas_hidden_with_js_shown_without`:**
  - Exactly 6 `#step-start .start-card__cta`. Each is an `a` whose parent is an `article.start-card`, with href `/get-in-touch/#book` and no `target`, `aria-hidden` or `tabindex`.
  - In `PACKAGE_CARDS` order the 4 package cards read "Free Consultation" (`btn--secondary`). The 2 instant cards read "Book Now" (`btn--primary`).
  - Nothing outside `article.start-card` has `start-card__cta`: check `.site-header a.btn--primary`, `#step-summary a.btn--primary`, `.cta-band a` and the FAQ link.
  - CSS (`assets/css/styles.css`): `re.search(r"html\.js \.start-card__cta\s*\{([^}]*)\}", css)` matches and contains `display: none !important`. `css.count("start-card__cta") == 1`. The `html:not(.js) .js-only…` rule's selector list does not contain `start-card__cta`.
- **New `test_extras_grid`:**
  - `#step-extras` has exactly one `.builder-options`, with classes `builder-options builder-options--extras`.
  - Its `label.builder-option` children's input values, in order, are `["on"] + [e["id"] for e in config.BUILDER["extras"]]`.
  - The first child is the `role="switch"` filters input.
  - `.builder-included` is outside the container.
  - In the CSS block (`/* Builder */`…`/* Motion */`):
    - `_decls(block, ".builder-options--extras")["align-items"] == "stretch"`
    - `re.search(r"@media \(min-width: 640px\) \{ \.builder-options--extras \{ grid-template-columns: repeat\(2, minmax\(0, 1fr\)\); \}", block)` matches
    - `_decls(block, ".builder-options")["grid-template-columns"] == "1fr"`
    - `_decls(block, ".builder-option")["min-height"] == "44px"`
    - no `grid-auto-flow` and no `order:` in the block.
- **New `test_backdrop_tier_limit_hooks`** (static, on `assets/js/builder.js`):
  - it contains `function visibleTiers`
  - it contains `'.builder-option--thumb:not([hidden]) .backdrop-thumb template'`
  - it does not contain `$$('.backdrop-thumb template')`
  - the body of `function chooseStart` contains `P.startState(data, id)`.

  On `assets/js/pricing.js`: the body of `function backdropChoices` contains `backdrop_level`.
- **`test_builder_js_unpacks_templates`:** unchanged. It still requires `if (IDS[i] === 'backdrop')`.
- **`test_validate_rejects`:** add the mutation `lambda d: _preset(d, "gold")["state"].update(backdrop="green-screen")`.
- **`test_faq_updates`:** also assert that the FAQ text contains "It is included in the Platinum package, and it costs $100 when you build your own or choose it for a Ready-Set-Booth or YOUR Booth." and does not contain "in a custom build".
- `test_backdrop_options`, `test_backdrop_images_are_lazy_templates` and `test_banner_template_wrapper_is_the_only_place_for_backdrop_images`: unchanged. The static HTML still has 25 radios and 48 templates.

#### CR4-6.4 `site_build/tests/test_site_extra.py`

**`test_booking_cta_counts`** becomes per page `(book, consult, js_book, js_consult)`. The JS view is `_booking_anchors(...)` minus anchors whose own `class` contains `start-card__cta`.

| Page | No JS | JS |
|---|---|---|
| `index.html` | (3, 0) | (3, 0) |
| `pricing/index.html` | (4, 5) | (2, 1) |
| `services/index.html` | (1, 2) | (1, 2) |
| `about-us/index.html` | (1, 0) | (1, 0) |
| `get-in-touch/index.html` | (1, 0) | (1, 0) |
| `404.html` | (1, 0) | (1, 0) |

Also assert that no page other than `pricing/index.html` contains a `.start-card__cta`.

`test_booking_links_go_to_book_section` stays as it is: it still checks every booking link, hidden CTAs included, for `/get-in-touch/#book` and no `target`.

`test_build.py::test_pricing_facts` is unchanged and must still pass.

#### CR4-6.5 Independent oracle (tester)

Regenerate the scratch oracle with these changes:
- The preset backdrop domain is the preset's cumulative tier list only.
- For every out-of-tier id on a preset, assert that `normalize` gives `backdrop: null` and that `missing` includes `backdrop`.
- `custom`, Ready-Set-Booth and YOUR Booth domains are unchanged.

Report the new state count and the mismatches (expected 0).

### CR4-7. Browser verification

Run headless Chrome with a temporary profile, at 1366x900 and 390x844 (touch), and at the extra widths listed. Submit nothing.

- **CTAs, JS on:**
  - For all 6 `.start-card__cta`, `getComputedStyle(el).display === 'none'`.
  - Tabbing from the Bronze radio through step 1 never focuses a card CTA. At 390 it reaches only radios and toggles.
  - The CDP `Accessibility.getFullAXTree` has no link named "Free Consultation" or "Book Now" inside `#step-start`.
  - Header "Book Now", Summary "Book Now" and CTA band "Free Consultation" are present and go to `/get-in-touch/#book`.
- **CTAs, JS off:** all 6 CTAs are visible (non-zero box), reachable by Tab and present in the AX tree.
- **Extras:**
  - At 390 and 639: one column, so all 6 options share the same left x and width.
  - At 640, 768, 900, 1024 and 1366: two columns. Left and right widths are equal (±0.5px). All left-column options share one left x, and all right-column options share one left x. In each row both options have the same top and height, including the Live slideshow gallery row with its note.
  - Every option is at least 44px tall.
  - The focus ring is fully visible (see CR4-3).
  - Tab order: Filters, Live gallery, Live slideshow gallery, Customized screens, Virtual props, Survey mode.
- **Backdrops:**
  - Visible option ids and visible tier titles are exactly as in CR4-4.2 for each of the 7 starts.
  - Bronze shows only the Bronze title; Silver shows Bronze and Silver; Gold shows three; Platinum, Build your own, Ready-Set-Booth and YOUR Booth show four.
  - Build your own also shows "No backdrop"; YOUR Booth shows "You provide the backdrop".
  - Arrow keys in the picker move only through visible options and wrap from the last to the first visible option.
  - Ready-Set-Booth + Barn Door is $350; YOUR Booth + any backdrop is $250.
- **Lazy loading:**
  - Gold, then step 3: no request for any Platinum thumbnail, and at most 17 thumbnail requests.
  - Bronze, then step 3: at most 4.
  - Back to step 1, Platinum, then step 3: Platinum thumbnails load now.
  - No-JS: 0 backdrop requests (CR3-19 A).
- **Start switching:** Platinum, then Green Screen ($1000 package), then step 1 and Gold. The total is $800 package, the stage shows Antique White Wood, and the live region says "Total $800. You save $90 (about 10%) with the Gold package.". Step 3 then shows no Platinum tier and no checked hidden radio.
- **CLS:** still 0 at 390 with JS on and off. At 1366 the only shift allowed is the known web-font swap.

### CR4-8. Files and budgets

**Modify:**
- `site_build/render.py`
- `site_build/static/js/pricing.js`
- `site_build/static/js/builder.js`
- `site_build/static/css/styles.css`
- `site_build/templates/pricing.html`
- `README.md`
- `site_build/tests/js/pricing.test.cjs`
- `site_build/tests/js/builder.test.cjs`
- `site_build/tests/test_builder.py`
- `site_build/tests/test_site_extra.py`
- `site/` (rebuild with `python -m site_build`)
- `.pipeline/changes.md`

**Do not modify:** `site_build/config.py`, `site_build/pricing.py`, `site_build/build.py`, `content/`.

**Budgets are unchanged (CR3-19 B):** JS ≤ 28,672 B, builder CSS block ≤ 12,288 B, `#builder-data` ≤ 8,192 B (unchanged bytes expected). If a budget is exceeded, STOP and report.

**`.pipeline/changes.md`:** append a "Change request 4" section with:
- the files changed
- JS, CSS and builder-data sizes against the budgets
- test results (pytest count, node count)
- the oracle result (CR4-6.5)
- the CR4-7 browser results, with screenshot paths
- any deviation.

### CR4 addendum: focus rings clipped by the step viewport (Tester fix)

Found by the coder in the CR4-3 focus-ring check and confirmed by the Tester: `.builder__viewport { overflow: hidden }` was flush with the option grids, so the outer 6px (3px outline + 3px offset) of the focus ring was clipped on every step's edge options (all steps except the hours slider). It predates CR4.

Fix (CSS only, no look change): `.builder__viewport { touch-action: pan-y; overflow: hidden; padding: 6px; margin: -6px; }`. The padding gives the ring room inside the clip; the equal negative margin keeps every option exactly where it was. `overflow: hidden` stays, so the step-slide animation is still clipped (the slide now has 6px of transparent bleed at the edges). Test: `test_builder.py::test_viewport_keeps_focus_rings_inside_the_clip` (padding at least outline width + offset, margin the negative of it, overflow still hidden). Browser check at 390, 639, 640, 900 and 1366 for every step.
