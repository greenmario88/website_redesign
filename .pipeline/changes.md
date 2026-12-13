# Package builder: changes (branch feature/package-builder)

The builder replaces the body of `/pricing/`. Nothing was committed or pushed, and no branch was switched.
`scraper/`, `content/media/` and `content/pages/` are untouched. `content/vendor/` is new.

## Owner decision (R6 exception)
The first pass stopped under R6. The only transparent Salsa 2 image (`Salsa_2_Booth_A_1.png`) shows the booth plus its black carry case, so it was not a clean whole-booth view.
The owner then approved using that image cropped to the booth only. This exception is recorded in the R6 line of `.pipeline/spec.md`.
- The crop is a straight rectangle and is the only pixel-level operation, followed by resizing. There is no background removal and no retouching.
- Alpha column runs in the original: case = x 281..477, fully transparent gap = x 478..483, booth = x 484..599.
- Crop = `(484, 295, 600, 871)`, the booth's own alpha bounding box. The result is 116x576 and contains no case pixels.

## Image provenance (spec section 2.7)
- Source page: https://photoboothsupplyco.com/pages/salsa-2
- Image URL: https://photoboothsupplyco.com/cdn/shop/files/Salsa_2_Booth_A_1.png (no `?width=`)
- Fetched (UTC): 2026-12-04T03:07:14Z, `curl -sSL --fail -A site-build/1.0`, one request per URL
- robots.txt: fetched OK. `User-agent: *` has `Allow: /` and does not disallow `/cdn/` or `/pages/`.
- sha256: `c2a2123027bb736a0035a2d9c22a798c5d93221c314c72e968006ff84467b520`
- Size: 87 KB (87,271 bytes). Pixels: 882x882. Mode: PNG RGBA.
- Transparency: yes. All four corner pixels have alpha 0, and the alpha bbox is (281, 295, 600, 871).
- Saved byte-for-byte at `content/vendor/salsa-2/Salsa_2_Booth_A_1.png`. A test pins the sha256.
- Other Salsa 2 images found (all JPEG, no alpha, so none usable): Salsa2-Starter.jpg 1426x802, Salsa_Mini_*.jpg 900x900 (a different product), Professional-Photos-020.jpg 5825x3883, salsa_2_launch_Photo_*.jpg 4000x5000, Captures-032.jpg 1080x1440, SalsaPhotos044.jpg 2316x3088, Salsa_Glam_4.jpg 2316x3088, SalsaPrintTemplates004.jpg 3600x2400.
- No hotlinking, no caption or credit (R7), and no `photoboothsupply` string in the output (tested).

Derivatives: `site/assets/img/salsa-2-116.png` (27 KB) and `salsa-2-116.webp` (4.8 KB).
The configured widths (240, 480) are clamped to the 116px crop width because the pipeline never upscales, so there is a single 116px variant. It is far below the 400 KiB limit, so the 480-to-400 fallback did not apply.
`.stage__booth` is shown at most 26rem (about 416px) tall, so the image is always downscaled.

## Files created
- `site_build/pricing.py`: `validate_builder`, `hours_price`, `max_custom_total` and `builder_json`.
- `site_build/static/js/pricing.js`: the pure engine, as a UMD module.
- `site_build/static/js/builder.js`: DOM wiring only.
- `site_build/tests/js/pricing.test.cjs`: 18 node:test cases.
- `site_build/tests/test_pricing_js.py`: the pytest wrapper around the node suite.
- `site_build/tests/test_builder.py`.
- `content/vendor/salsa-2/Salsa_2_Booth_A_1.png`.
- Generated: `site/assets/js/pricing.js`, `site/assets/js/builder.js`, `site/assets/img/salsa-2-116.{png,webp}`.

## Files changed
- `site_build/config.py`:
  - `ImageSource.dir` and `IMAGES["salsa-2"]` (the booth-only crop, `dir="vendor"`)
  - `PICTURES["builder-stage"]`
  - `BACKDROP_LEVELS`, `BUILDER`, `PACKAGE_CARDS`, `INSTANT_CARDS`
  - the pricing `Page.description`
- `site_build/build.py`:
  - image source dir
  - `validate_builder` is called first
  - copies the two new JS files
  - new ctx tokens (`builder`, `package_cards`, `instant_cards`, `alacarte_table`, `builder_data`, `page_scripts`); they are `""` on every other page
- `site_build/render.py`: `package_cards_html`, `instant_cards_html`, `alacarte_table_html`, `builder_html`, and `priceRange` is now "$150–$1200".
- `site_build/templates/base.html`: `{{page_scripts}}` after the `main.js` tag.
- `site_build/templates/pricing.html`: rewritten.
  - Order: builder, Compare Packages, Instant Book, à la carte table, CTA band, FAQ.
  - FAQ answers updated as the spec lists, and the slide-show question is now "What do I need for the live slide show?".
  - Custom lighting is removed everywhere.
- `site_build/templates/index.html`: teaser lead now ends "or build your own".
- `site_build/static/css/styles.css`: `[hidden]` rule, `--color-chroma`, the card `h3` selector, the Builder block and the price table, and the reduced-motion additions.
- Tests updated as the spec lists:
  - `test_build.py`: Silver "All 6 Filters", both JS files in expected files, no builder ribbon when the label is empty.
  - `test_site_extra.py`: pricing booking counts become (4, 5).
  - `test_images.py`: `ImageSource.dir` defaults to "media".
- `README.md`: "Pricing builder" subsection, plus the `FEATURED_LABEL` note.
- `.pipeline/spec.md`: the R6 line now records the owner's approved exception.
- `site/`: regenerated. Two builds into separate dirs were byte-identical, and the committed `site/` matches a fresh build.

## Sizes against the budget
| Item | Size | Budget |
|---|---|---|
| `pricing.js` + `builder.js` | 9,400 + 10,612 = 20,012 B | 20,480 B |
| Inline `#builder-data` | 3,604 B | 4,096 B |
| Builder CSS block | 7,004 B | 8,192 B |
| Image weight (all) | 2.6 MB | 5 MB |

## Test results
- `python -m pytest -q`: **273 passed**. This includes the node wrapper and runs against both the fresh build and the committed `site/`.
- `node --test` (`pricing.test.cjs`): **18 passed**, 0 failed. It covers spec cases 1 to 17 plus option price text.
- New test that the Salsa derivative is booth-only:
  - the crop columns are exactly the booth, with the gap to the left and everything to the right fully transparent
  - the PNG derivative fills the full width and has the booth's aspect ratio
- Live check (headless Chrome, temporary `--user-data-dir`, DevTools device emulation at 1366x900 and 390x844 with touch): **100 of 100 checks passed**, with no page exceptions.

| Flow | Observed | Expected |
|---|---|---|
| Build your own: starts at "—", Next disabled until each step is chosen | yes | yes |
| Build your own, 5h + No backdrop + None overlay + 1 photo | $390 | $390 |
| Gold preset | $800, "You save $90 (about 10%) with the Gold package" | same |
| Gold + Backdrop 4 | $800 | $800 (D4) |
| Gold + Green Screen | $890, "Custom build: based on Gold" | $890 |
| Gold reverted | $800 | $800 (D1) |
| Gold at 5h | $935 | $935 |
| Reset to Gold package | $800, focus on `.builder__mode` | same |
| Ready-Set-Booth | $250 | $250 |
| Ready-Set-Booth + filters, then + screens (2h) | $370, then $470 | $470 |
| Ready-Set-Booth + Backdrop 3 | $570 | $570 |
| Ready-Set-Booth at 4h with all of the above | $660 | $660 |

Other live-check results:
- The backdrop swatch swaps behind the Salsa image for placeholder-1, 3 and 4, Green Screen and own.
- The caption reads "No backdrop (I'll provide my own)" for `own`.
- Ready-Set-Booth and the presets hide the `own` option. Photo and Live gallery show locked as "Included with Ready-Set-Booth".
- Copy my build: the clipboard write was not permitted in headless mode, so the fallback textarea appeared with "Press Ctrl/Cmd+C to copy." and contained the build text (including "Total: $935"). The native "Copied." path was not exercised here.
- Book Now has `href="/get-in-touch/#book"` and no `target`. It was not clicked and nothing was submitted.
- Touch swipe at 390: a swipe left or right changes step only once a start is chosen, and it is blocked before one is chosen. A short swipe and a mostly-vertical swipe are ignored.
- Keyboard at 390: Space selects, and Enter on a radio neither submits nor advances. Enter on Next advances and focus moves to the legend. Arrow keys move within the hours radios.

Screenshots are in `/private/tmp/claude-501/-Users-greenmario-claude-projects-website-redesign/fd003ffe-97eb-4276-ad81-625d1ad0dc90/scratchpad/screens-builder/`, named `1366-01..10-*.png`, `390-01..12-*.png`, plus `results.json`.
The server was stopped.

## Deviations and things to know
1. **BUILDER carries no level order.** The spec keeps `BACKDROP_LEVELS` outside `BUILDER` and also requires `#builder-data` to equal `BUILDER`. `pricing.js` therefore derives the level order from the first appearance of each level in `backdrops`. To make that safe, `validate_builder` also rejects backdrops that are not listed in ascending level order. This guard is not in the spec's list.
2. **Image pipeline.** The configured widths (240, 480) clamp to 116 because the booth-only crop is narrow. See the derivative sizes above.
3. **JS size.** Both JS files were tightened to fit the 20 KB budget.
4. **Mobile stage.** At 390px, a two-line caption (for example "Backdrop 3 (placeholder)") can overlap the base of the booth slightly. This is cosmetic.
5. **Old screenshots.** The first live run's screenshots were overwritten in place by the rerun. Some first-run expectations had been miscomputed in my driver (I applied extras at 4h rather than the spec's 2h base). The app was correct, and the driver was fixed and rerun.
6. **FAQ question text.** The spec's "What do I need for the live slide show?" replaced "What do I need for the Platinum live slide show?".

## Testing (independent test pass)
Price oracle: written from the spec text alone (before reading `pricing.js`), then compared with `pricing.js` in node.
- **408,960 valid states** covering every start (Build your own, Bronze, Silver, Gold, Platinum, Ready-Set-Booth, YOUR Booth) x every hours x backdrop x overlay x photo-subset x filters x extras-subset. **0 mismatches** in total or mode. Mode counts: alacarte 86,400, custom 287,986, package 14, instant 34,560.
- Package savings from my own calculation: Bronze 445/45 (10.11%), Silver 665/65 (9.77%), Gold 890/90 (10.11%), Platinum 1110/110 (9.91%). All in 9-11%, and `quote().savings` matches (amount and `Math.round` percent).
- Extra edge checks, all passing: price-until-changed and undo (300 random walks per start), backdrop inclusion levels, Green Screen included only by Platinum, `own` only for Build your own and YOUR Booth, YOUR Booth overlay choices `["own","custom"]`, Instant Book extra hours at $45, the single +$100 for 3 or 4 photo options, at least one photo required, filters $120, hours 2-6 bounds (rejects 0, 1, 7, 2.5, NaN, '4', null, undefined), max 1200/1195/1095 and min 150/200.
- Added to `site_build/tests/js/pricing.test.cjs`: cases 18-24 (18 -> 25 node tests). Added `test_layout_regressions_found_in_browser_pass` to `test_builder.py`.
- Content: no "lighting" anywhere in `site/`; all 4 package cards, 2 Instant Book cards, table and FAQ match the spec; priceRange "$150-$1200"; home teaser text correct; all 19 Book Now / Free Consultation links go to `/get-in-touch/#book` with no `target`.
- Headless Chrome at 1366 and 390 (temporary profiles, nothing submitted): keyboard-only walk through all 7 steps, live region ("Total $935. Custom build: based on Gold." then "Total $800. You save $90 ..." after undo), reduced motion (no step animation or backdrop crossfade), no-JS (builder hidden, 6 cards, 19-row price table, FAQ, all usable).

Bugs found and fixed (CSS/JS only, `site/` rebuilt):
1. Step pill bar at 900-1366: the 7th pill ("7. Summary") was clipped, and reaching step 7 did not scroll it into view. Fix: `flex-wrap` at >=900px (all 7 pills visible, 2 rows), and `goTo` scrolls the current pill into view in the horizontal bar on mobile.
2. Mobile (<900px): the sticky total bar covered a focused Next/Back or option (keyboard focus on Next at the Overlay step landed beneath it). Fix: `scroll-margin-bottom: 11rem` on builder inputs, buttons and options below 900px.
3. Stage caption at 390: `left:50%` made the absolute caption shrink to half the stage width, so two-line captions overlapped the booth base by 16px. Fix: `width: max-content` (one line, 0px overlap).
4. Keyboard focus ring of an option was partly painted over by the next option. Fix: `z-index: 1` on the focused option.
JS is now 20,264 B of 20,480 B.

Reported, not fixed:
- Salsa image: the derivative is 116x576. At 1366 the stage is 83.8x416 CSS px, so at devicePixelRatio 2 it needs 832 device px tall and is upscaled 1.44x (slightly soft edges and dots). At DPR 1 (0.72x) and at 390 (0.78x at DPR 2) it is downscaled and sharp. Needs a design call: cap the height near 288px, or get a larger source.
- With 7 pills wrapped at 900-1366, "7. Summary" sits alone on a second row. Cosmetic.
- The Instant Book cards do not state "extra hours up to 6 at $45" (the spec keeps that text unchanged). It appears in the price table note and FAQ.

Final: `pytest` 275 passed (built and committed site), node suite 25/25. Server and Chrome stopped.
Screenshots: `.../scratchpad/screens-builder-test/` (1366-*, 390-*).

## Review fixes
Owner decisions A, B and C are recorded as requirements at the end of `spec.md`.
- **A. Salsa size:** `.stage__booth` is 18rem on desktop (576 device px at DPR 2, equal to the 576px source) and 12rem on mobile. Stage min-height is 22.5rem on desktop. `sizes` is `(min-width: 900px) 58px, 39px`. Measured at DPR 2: 1366 shows 58x288 CSS px (scale 1.0 of the source); 390 shows 38.7x192 (downscaled).
- **B. Step bar:** 4 + 3 grid at 900-1199, one row of 7 at >=1200 (padding .3rem, no border, gap .15rem, .82rem font). Checked in headless Chrome at 900, 1024, 1199, 1200 and 1366: 2 rows / 1 row as intended, no clipping, buttons still 44px high. (The media rules had to move below the base button rule, or the base padding won.)
- **C. Copy removed:** "Choose everything yourself" and the "Selections set/reset" announcements are gone. The live region says only "Total $X. <mode or savings>." Start and reset force the announcement. Verified: Gold, Bronze, Build your own ("Total $0. Build your own (à la carte)."), Ready-Set-Booth, change to 5h ("Total $935. Custom build: based on Gold."), reset ("Total $800. You save $90 ...").
- **1. Levels:** `BUILDER["levels"]` is embedded in `#builder-data`; `pricing.js` uses `d.levels`. `validate_builder` requires `levels` to match and rejects a preset or Instant Book level that is unknown or unused by any backdrop. The earlier "ascending backdrop order" guard was removed (no longer needed). New pytest `test_backdrop_level_must_be_used_by_a_backdrop` (no node) covers the reviewer's repro; node test `21b` covers the engine.
- **2. Provenance:** `content/vendor/salsa-2/SOURCE.md`; README points to it.
- **3. Budgets:** JS 24,576 B, builder-data 6,144 B (spec and test updated).
- **4. Layout jump:** `#build` has no `hidden`. CSS: `#build[data-builder]{display:none}` and `html.js #build[data-builder]{display:block}`. `builder.js` no longer touches it. CLS measured with a PerformanceObserver: **0** at 1366 and 390. No-JS (script execution disabled): builder `display:none`.
- **6. Copy fallback:** `renderSummary` hides and clears the textarea and the status on every render. Verified: fallback shown after Copy; after changing hours to 6 it is hidden and empty.
- **8. `[hidden]` rule:** contact page at 1366 (temporary profile, nothing typed): HoneyBook embed renders (iframe present, 961px high), fallback `display:none`, no exceptions. No change needed; the rule stays global.
- **9. f-string:** the nav builder in `render.py` no longer has a backslash inside an f-string expression (all `site_build/*.py` parse with `feature_version=(3,10)`). README says "Requirements: Python 3.10+."
- **10. Tests:** node 21 now does Gold -> 5h -> 4h on the live state and undoes a chain of changes one by one for every start. `builder.js` exports pure helpers (`modeText`, `liveText`, `needText`, `allowedIndex`) when `module` exists, tested in `tests/js/builder.test.cjs` (no DOM). The CSS-grep layout test is replaced by tests that parse the CSS: booth height vs. derivative pixel height and `sizes`, step-bar rules and labels, no-JS visibility rule. The pytest wrapper runs every `*.test.cjs`.
- **11. Nits:** removed `featured_class`/`featured_ribbon` (unused), deduped `.stage__backdrop--old` z-index, removed blank lines in `<head>` (collapsed in `build.py`).

Sizes: JS 9,193 + 11,451 = 20,644 B (budget 24,576); `#builder-data` 3,651 B (6,144); builder CSS 7,716 B (8,192).
Tests: `pytest` 287 passed (built and committed site); node 30/30 (pricing 26, builder helpers 4). Two builds are byte-identical and match `site/`.
Screenshots: `/private/tmp/claude-501/-Users-greenmario-claude-projects-website-redesign/fd003ffe-97eb-4276-ad81-625d1ad0dc90/scratchpad/screens-builder-fixes/` (`bar-900|1024|1199|1200|1366.png`, `page-*.png`, `1366-*`, `390-*`, `contact-1366.png`, `pricing-nojs-1366.png`, `results.json`). The server and Chrome were stopped.

## Change request 3

Branch feature/package-builder, uncommitted. `scraper/`, `content/media/` and `content/pages/` untouched.
Spec correction applied (owner): the Ready-Set-Booth guest-photos label is "Standard Template (name on photo)" in both the card and the builder (`overlay_labels`). The three spec lines that said "name on photo template" were updated.

### Files changed
- `content/vendor/backdrops/` (new): 24 owner JPEGs copied byte-for-byte (cmp verified; 4 from `Selected/Bronze/`) and `SOURCE.md` (publish-permission line, then a table of name, original relative path, bytes, size, mode, sha256).
- `site_build/config.py`: new budgets; `BACKDROP_PHOTOS`; IMAGES/PICTURES loop (`backdrop-<id>`, `backdrop-thumb-<id>`, `backdrop-stage-<id>`, no crop); `BUILDER` (24 real backdrops + `own`, new overlay labels, YOUR Booth `standard/custom/own`, `custom_start.overlay = standard`, presets/RSB default `antique-white-wood`); card copy per O7.
- `site_build/pricing.py`: kebab-case backdrop id check; new `custom_start` rules.
- `site_build/render.py`: price table removed; cards are now step-1 start cards (radio + label on title, toggle, Selected marker); new step order and ids; slider; tiered thumbnail picker; stage frame with 24 hidden photos and caption outside the frame; `js-only` markers.
- `site_build/build.py`: new `builder_html` call, tokens removed, backdrop budget check.
- `site_build/templates/pricing.html`: `#packages`, `#instant-book`, `#a-la-carte` removed; FAQ wording.
- `site_build/static/js/pricing.js`: `missing()` ids, quote order and labels, preset hours deltas.
- `site_build/static/js/builder.js`: new IDS and NEED, `hoursValueText`, slider (touched flag, ticks, keyup, input/change/click), card toggle and card click, photo-based stage with crossfade (instant under reduced motion), tier notes, swipe exclusion on the slider.
- `site_build/static/css/styles.css`: builder block rewritten (CR3-8 to CR3-13), `--color-chroma` and price-table rules removed.
- Tests: `tests/test_builder.py`, `tests/js/pricing.test.cjs`, `tests/js/builder.test.cjs`, `tests/test_build.py` (alt exemption). `README.md`. `site/` rebuilt.

### Per-file verification (2.3)
All 24: JPEG, `verify()` and reopen OK, mode RGB, ICC profile "sRGB IEC61966-2.1" (no CMYK or non-RGB profile). Sizes: 1280x1280 (7 files: Autumn Balloon Arch, Bohemian Wedding, Elegant Lights, Emerald Watercolor, Firefly Wedding Arch, Luxury Marble Swirl, Blue Lights/Pillow) and 1629x1500 (17). No stop condition.

### Sizes against budgets (CR3-14)
| Item | Measured | Budget |
|---|---|---|
| All images in `site/assets/img` (260 files) | 10.41 MiB | 12 MiB |
| `backdrop-*` (192 files) | 7.83 MiB | 9 MiB |
| Largest `-160`/`-320` file | 31,694 B | 40 KiB |
| Largest image file | 216,261 B | < 400 KiB |
| Inline `#builder-data` | 6,992 B (final, after the banner boxes and clips; 5,113 B when this table was first written) | 8,192 B |
| `pricing.js` + `builder.js` | 9,584 + 14,690 = 24,274 B | 24,576 B (302 B spare) |
| Builder CSS block | 9,704 B | 10,240 B |
`site/pricing/index.html` is 82,093 B (24 stage and 24 thumbnail pictures server-rendered).

### Tests
pytest: 298 passed. node: 36 passed (pricing + builder suites, also run by pytest). Two builds into fresh dirs (one `--force`) are byte-identical, and equal the committed `site/`.

### Live check (headless Chrome 158, temporary profile, CDP emulation at 1366x900 and 390x844 touch; nothing submitted)
- Totals: Gold $800; Gold 5h $935 (custom, based on Gold); Gold + An Antique Love $890 (custom); RSB + Barn Door $350; YOUR Booth + Custom Photo Template $200; Build your own untouched $0, after touching the slider $200. Same at both sizes.
- Slider: untouched shows "Not chosen yet", dimmed thumb, Next disabled with the hours message, valuetext "Not chosen yet". Chosen by track click, tick tap, drag and arrow keys; keyboard Home/End/Arrow verified; valuetext matches the visible line ("4 hours, $345", "5 hours, +$135", "4 hours, included"). Gold 5h then 4h returns to $800 package. Touch drag on the slider does not change step. Tick centres are 0.0 px from thumb centres at 320, 390 and 1366; tick hit areas are 44x44.
- Cards: below 900 px lists are collapsed with a working toggle (aria-expanded and text change, selection unchanged); tapping the card body, title label or pressing Space selects; tapping the CTA or toggle does not. At 1366 no toggles. No-JS: 6 full cards, ribbon, new wording, CTAs link to `/get-in-touch/#book`, and no radios, toggles, stage, step bar, Next or Build your own.
- Network: first load 6 images, 0 backdrop. After Gold: 1 (the default stage image). On step 3: 24 thumbnails at 1366 (only -160 files) and 16 at 390 (lazy, only -320 files), no 640/960 thumbs.
- Step bar at 900, 1024, 1199 (4+3) and 1200, 1366 (one row): no clipping or overflow, buttons >= 44 px.
- CLS: 0 at 390 and 0 at 1366 with JS off; 0 at 390 with JS on. At 1366 with JS on it is 0.007 (stable across runs). That shift is the Google Fonts swap (Poppins/Inter) reflowing card text; with fonts blocked it is exactly 0. The same swap gives 0.014 on `/` and 0.054 on `/services/`, so it pre-dates this change.
- Reduced motion: stage photo swaps instantly; otherwise a 320 ms crossfade.
- Screenshots: `/private/tmp/claude-501/s/994574292765/scratchpad/screens-cr3/` (stage-*, all-* and contact-sheet-desk.png, slider-*, cards-*, nojs-*, picker-*, stepbar-*).

### Deviations and items needing a decision
1. **Stage composition: banner overlap (spec says STOP and report; no per-photo positioning added).** The booth is centred at bottom 6% / height 56%: top at 38% (desktop) or 40% (mobile) of the frame, base at 94%, centred to 0.0 px. The three required photos hold (Gold Foil, Elegant Lights & Greenery, Luxury Marble Swirl). But on 9 of the 1629x1500 mock-ups the white banner text starts left of centre and runs across 89.5-95.3% of the frame height, so the booth base covers the first letters: An Antique Love, Antique White Wood (the default backdrop for Bronze/Silver/Gold/Platinum/RSB), Earth Tone Portrait, Floating Lights, Gold Light Bokeh, Light Rock Wall, Old Brick Wall, Royal Blue & Floral, Wedding Courtyard. Raising the base to about 89% would clear the text but violates "base at or just below the panel bottom (92%)". See `contact-sheet-desk.png`. Needs an owner/planner decision.
2. **Slider touch tap on the thumb.** Chrome fires no click/input/change for a touch tap on the thumb itself (Build your own starts with the thumb at 2). I added a `pointerup` listener to the slider so that tap counts, per the spec's intent that a tap counts even when the value stays 2. Not in the spec's event list.
3. **No-JS image weight.** With scripting disabled Chrome ignores `loading="lazy"`, so a no-JS visitor downloads all 48 hidden backdrop images (24 stage + 24 thumbnails). JS users download none until needed.
4. Mobile stage: on Luxury Marble Swirl the booth base touches the top of the banner text at 390 px (not covered).

### Change request 3: banner as top layer (owner decision, CR3-18 in spec.md)
The booth did not move. The printed name banner is now a composite layer drawn in front of the booth's base; the original photos are untouched.
- `config.py`: `_BANNERS` holds the box `[x0, y0, x1, y1]` (% of the photo) for the 18 photos with a bottom banner; `BUILDER["backdrops"][i]["banner"]` carries it (null for `own` and the 6 top-left-banner photos: Autumn Balloon Arch, Bohemian Wedding, Elegant Lights & Greenery, Emerald Watercolor, Firefly Wedding Arch, Sweet Dream Bokeh). `ImageSource.box` and `IMAGES/PICTURES["backdrop-banner-<id>"]` are generated in the same loop.
- `pricing.py`: validates the box (0..100, x0 < x1, y0 < y1, four numbers, key required, null for `own`).
- `images.py` `make_banner_derivatives`: resizes the whole photo like the stage derivative, then crops the integer box, so non-banner pixels match the photo. 144 files (18 photos x 4 widths x jpg/webp), named by crop width.
- `render.py` + CSS: `.stage__photo > .stage__art > picture + .stage__banner` (server-rendered, % position from the box); z-index photo 1 < booth 3 < banner 4, `.stage__frame` isolates. No JS change (builder.js and pricing.js stay 24,274 B).
- Boxes (x0, y0; x1 = y1 = 100): an-antique-love 24.6/91.6, antique-white-wood 24.6/91.5, barn-door 18.4/91.5, color-smoke 29.2/91.6, earth-tone-portrait 31.1/91.6, floating-lights 33.9/91.6, gold-foil 29.2/91.6, gold-light-bokeh 29.2/91.6, green-screen 13.6/91.6, hedge 23.2/91.6, light-rock-wall 19.3/91.6, luxury-marble-swirl 18.8/91.6, old-brick-wall 43.5/91.6, blue-lights 43.5/91.6, red-rose-wall 19.3/91.6, royal-blue-and-floral 19.3/91.6, red-walkway 27.0/91.6, wedding-courtyard 12.6/91.5. x0 is the bottom-left end of the banner's slanted edge.
- Sizes: banner files 691 KiB (largest 16,517 B); backdrop-* 8.50 MiB of 9; all images 11.09 MiB of 12 (404 files); `#builder-data` 6,992 B of 8,192 (5,805 B before the clips); builder CSS block 10,164 B of 10,240; `pricing/index.html` 100 KB.
- Live check (Chrome, DPR 2, 1366 and 390): all 24 names fully readable, the base disappears behind the banner, no visible seam; with the booth hidden the banner/no-banner difference sits only inside the box (sub-pixel anti-aliasing on the lettering). First load: 0 backdrop images; after choosing Platinum: 1 stage image plus its banner. Crossfade keeps the banner at z4 and fades the old banner; reduced motion swaps instantly. CLS unchanged (0 at 390, 0.007 at 1366 from the web-font swap).
- Tests: pytest 310 passed, node 36 passed; builds are deterministic.

## Testing: Change request 3
Independent pass. Price oracle written from the spec text before reading `pricing.js` (scratchpad `oracle/oracle.py`), compared with `pricing.js` in node.

- **Price check: 2,209,536 states, 0 mismatches in total or mode.** Every start (Build your own incl. untouched hours / no backdrop / no overlay / empty capture; Bronze, Silver, Gold, Platinum; Ready-Set-Booth; YOUR Booth) x hours x backdrop (24 real + "No backdrop" where offered) x Guest Photos x all capture subsets x filters x all 32 extras subsets. Normalize round-trip on a sample: 0 differences. Also checked: cumulative tier inclusion (Platinum includes Green Screen), Ready-Set-Booth includes any 1 of 4 Bronze (others +$100), YOUR Booth Standard $0 / Custom +$50 / You Provide $0 and its You Provide default, every other start defaults to Standard Template, untouched Build your own = $0 and Next blocked, savings 445/45, 665/65, 890/90, 1110/110 (10%), hours deltas (Gold -$55/+$45/Included/+$135/+$180).
- **Node tests added** (`pricing.test.cjs` 29-32): approved names/tiers/order, tier inclusion, the full-product oracle (the 2.2M states, about 1.5 s), untouched slider and savings. Node: 40 tests pass.
- **Content:** no price table, no `#a-la-carte/#packages/#instant-book`; 6 cards in step 1 with full copy and new wording (Bronze "Choice of 4 Bronze Level Backdrops", Gold "...Gold or Below Level Backdrop", RSB "Choice of any Bronze Level Backdrop", RSB "Standard Template (name on photo)", YOUR Booth "Your own photo template"); visible text has no "overlay" or "photo option" on any page ("overlay" survives only in internal ids/names); "Capture Types" in builder tab, legend, cards, FAQ; FAQ consistent; `priceRange` "$150-$1200" (home page only); every Book Now / Free Consultation on all 6 pages goes to `/get-in-touch/#book`, no `target`; backdrop ids, names, tiers, files and alt texts equal the spec table in order (24/24); the 24 originals in `content/vendor/backdrops/` equal `/Users/greenmario/Downloads/Selected/` byte for byte (24 files, 4 from `Bronze/`); SOURCE.md has the permission line, correct bytes/sha256/relative paths and no absolute paths.
- **Bug found and fixed: banner layer floor pixels covered the booth base** (Old Brick Wall, Blue Lights; measured 1,217 and 578 booth pixels at 1366, 508 and 297 at 390, DPR 2; 0 of the other 16). Fix: per-backdrop `clip-path` polygon (see the CR3-18 addendum in spec.md). Re-measured after the fix: 0 floor-covered booth pixels on all 18 backdrops at both sizes; zooms looked at. Floating Lights (x0 33.9) was not affected: its edge is left of the booth at every booth row. Tests added: `test_banner_clip_polygons`, `test_banner_clip_validation` (4 cases). pytest 316 pass. Builds byte-identical (normal vs `--force`) and equal to `site/`.
- **Interaction (headless Chrome, CDP, 1366 and 390 DPR 2, nothing submitted, links neutralised):** all passed. Slider: untouched ($0, "Not chosen yet", dimmed, Next disabled with hours message), chosen by thumb tap (touch pointerup), tick tap (44x44), track tap, drag, ArrowRight/Left/Up/Down, Home, End, PageUp; valuetext matches the visible line ("4 hours, $345", "5 hours, +$135", "4 hours, included"); Gold 5h $935 then 4h back to $800 package; drag and touch swipe on the slider never change step; swipe on the legend does; Enter does not submit or advance; ticks centred within 0 px at 320, 390, 1366. Cards: toggle (aria-expanded, text) and CTA tap do not select; body tap, title label and Space select. Picker: arrows move through the single radio group in DOM order (Right/Left/Down all just step by one), Space selects; Gold + Platinum backdrop $890 custom; tier notes correct. Live region: "Total $X. ..." about 400 ms after the last change. Focus: each step (Next, Back, tab) moves to that step's legend; reset focuses the mode line. Reduced motion: 1 visible photo, no leaving class, no step animation; normal motion has `is-leaving`. CLS (real taps through all 7 steps): 0 at 390, 0.007 at 1366 (web-font swap, as before), 0 with JS off.
- **First-load images (JS on):** 6 at both sizes, 0 backdrop (1366: 21,748 B; 390 DPR 2: 33,430 B).
- **No-JS image weight:** all hidden backdrop images are fetched: 73 images total, 66 of them backdrop (24 stage + 24 thumbnails + 18 banners; the coder's "48" omitted the banners), all WebP. At 1366 DPR 1: 1,026,100 B total (backdrop 1,000,052 B). At 390 DPR 2: 2,053,652 B total (backdrop 2,008,994 B). Not fixed (design decision).
- Screenshots: `/private/tmp/claude-501/s/994574292765/scratchpad/screens-cr3-test/` (`zoomsheet-base-*` before, `zoomsheet-fix1-*` after, `stage-fixed-oldbrick-bluelights.png`, `slider-*`, `desk-nojs.png`, `mob-nojs.png`).

## Review fixes (CR3)
Owner decisions A (lazy backdrop images) and B (new budgets) are recorded as requirements in spec.md CR3-19, together with the hardening rules (C) and the approved deviations (D: the slider `pointerup` listener, and the `.stage__photo` flex / `height: auto` layout).

**Files changed**
- `site_build/render.py`: each stage photo (with its banner layer) and each thumbnail picture now sits inside a `<template>`; nothing in it is requested.
- `site_build/static/js/builder.js`: `unpack()` clones a template into place. The stage photo is cloned the first time its backdrop is shown (`fill()`); all thumbnail templates are cloned on the first `goTo` into step 3, before the step is unhidden. The banner's `.stage__art` gets `is-ready` on the photo's load (or at once if complete).
- `site_build/static/css/styles.css`: `.stage__art:not(.is-ready) .stage__banner { visibility: hidden }` (review item 7: the banner never shows before its photo).
- `site_build/config.py`: stage photos and banners are `eager` (they are only cloned when needed); thumbnails stay lazy. New budgets (16 MiB all images, 12 MiB `backdrop-*`). `_BANNERS` / `_BANNER_CLIPS` renamed `BANNER_BOXES` / `BANNER_CLIPS`; new explicit `NO_BANNER_IDS`.
- `site_build/pricing.py`: new `validate_backdrop_photos` (keys must be photo ids, boxes == clips, no photo in both or neither list); `validate_builder` now requires x1 = y1 = 100 for a banner (the clip polygon and CSS assume the bottom-right corner) and parses `banner_clip` as a polygon of 3+ `x% y%` pairs within 0..100.
- `site_build/build.py`: calls `validate_backdrop_photos`; after generating images it deletes every file in `assets/img` that this run did not write (derivatives, favicons kept).
- `site_build/images.py`: derivatives made with a crop or banner box store a stamp of it (JPEG comment, WebP XMP, PNG text); a changed crop or box now regenerates them even if the source mtime is older.
- Tests: `test_builder.py` (budgets 28,672 / 12,288; template markup, JS and CSS hooks; table validation; landscape sources; polygon and x1/y1 validation; `_inner()` helper because CSS selectors do not look inside `<template>`), `test_images.py` (box and crop change invalidate the cache), `test_build.py` (orphan removal).
- `README.md`: "Pricing builder" now has the 7 real steps for adding or replacing a backdrop, how backdrop prices are set (one `"price": 100` in the comprehension), the lazy-loading note and the new budgets; the "crops it to the booth only" sentence moved next to the Salsa 2 provenance sentence.
- `.pipeline/spec.md` (CR3-19 and the budget tables) and the stale `#builder-data` sizes in this file (now 6,992 B).

**Sizes vs the new budgets**
| Item | Measured | Budget |
|---|---|---|
| `pricing.js` + `builder.js` | 9,584 + 15,465 = 25,049 B | 28,672 B |
| Builder CSS block | 10,230 B | 12,288 B |
| `#builder-data` | 6,992 B | 8,192 B |
| `backdrop-*` images (336 files) | 8,923,064 B (8.51 MiB) | 12 MiB |
| All images (404 files) | 11,630,530 B (11.09 MiB) | 16 MiB |

**Tests:** full `pytest -q` 341 passed (site_build/tests alone: 263; includes the node suites and both built and committed `site/`). Two `--force` builds into fresh dirs are byte-identical and equal the committed `site/`.

**Live check** (headless Chrome 158, temporary profile, CDP at 1366x900 and 390x844 touch, DPR 2, nothing submitted)
- First load JS on: 6 images, 0 backdrop at both sizes.
- Choosing Gold: +2 images (`backdrop-antique-white-wood-960.webp` and its banner `-724.webp`). Every later backdrop: its photo plus its banner (none for the 6 top-left-banner photos).
- Step 3: 1366 loads 23 thumbnails at first (`-320`), the rest lazily; 390 loads 15, the rest on scroll. No 640/960 thumbnails.
- No JS: 7 image requests, 0 backdrop requests, **0 backdrop bytes** (46,035 B of images in total), at both sizes.
- CLS: 390 is 0 with JS on (full walk through backdrops) and off; 1366 with JS off is 0; 1366 with JS on is 0.007 (the web-font swap, 0 with fonts blocked).
- Totals: Gold $800; Gold at 5h $935 (custom, based on Gold); Ready-Set-Booth + Barn Door (Silver) $350; Gold + An Antique Love $890; same at both sizes.
- After each choice the stage has the photo and banner visible together (`is-ready` set, banner visible); stage and picker screenshots looked right (booth base behind the banner, no floor pixels over the booth on Old Brick Wall and Blue Lights).
- Screenshots: `/private/tmp/claude-501/s/994574292765/scratchpad/screens-cr3-fixes/`.

**Incident (disclosure):** while editing, a bad one-liner of mine truncated the untracked `site_build/tests/test_builder.py`. I rebuilt it from the recorded session transcripts (last full copy plus every later edit, replayed in order). It matches the earlier line anchors, the earlier test names and the earlier 316-test total plus the new tests, and passes, but please review it, since it was never committed.

## Re-check (CR3 review fixes)
Independent pass over the CR3 review fixes and the reconstructed `site_build/tests/test_builder.py`. Nothing committed or pushed; branch unchanged.

**test_builder.py audit.** Compared against every test name recorded in the earlier sessions: nothing lost. The four names no longer present were deliberately replaced (`test_alacarte_table` -> `test_no_alacarte_table`, the two `build_section_*` tests -> `test_build_section_always_shown_and_js_only_parts`, `test_layout_regressions_found_in_browser_pass` -> the CSS-parsing tests). No vacuous, duplicated or silently skipping tests found (full run shows no skips). Gaps found and added (4 tests): "overlay" / "photo option" absent on all six pages, in text-bearing attributes, in every `#builder-data` label and in the sentences in builder.js and pricing.js (the old test only looked at /pricing/ text); step legends "Capture Types" / "Guest Photos"; slider markup starts untouched with Next disabled and Back hidden; template wrapper counts (48 templates, 18 banners, none live).
Mutation checks, run on a scratch copy of the project (real files verified unchanged by hash): 24 mutations, all killed: backdrop tier change, order swap, banner box removed, banner layer not rendered, "overlay" in card copy, "Photo Options" in card copy, Salsa PNG byte changed, Salsa crop widened, thumbnail template wrapper dropped, stage template wrapper dropped, banner clip changed, `is-ready` CSS rule removed, `cloneNode` removed, step label changed, booking href changed, backdrop budget lowered, "overlay" in a JS message, legend renamed, slider not untouched, orphan cleanup widened (2 variants), banner `error` handler marks ready, `complete` shortcut without pixels. One mutation survives by design: changing an option price in config (data is compared with config, and the price is not pinned independently here; pricing.test.cjs and the oracle pin it).

**Bugs fixed**
1. `builder.js` `fill()`: a photo that failed to load still revealed its banner (a failed `<img>` is `complete` with `naturalWidth` 0, and an `error` handler also marked it ready). Now the banner shows only on `load` or when the image is complete with pixels. Verified live with a blocked photo (banner stays hidden) and a held photo (hidden until it arrives). Test added to `test_builder_js_unpacks_templates`.
2. `build.py` orphan cleanup deleted every file under `assets/img` (hand-placed files, subfolders' files, symlinks) not written this run. It now deletes only flat generated derivatives (`<name>-<digits>.jpg|webp|png`) directly in `assets/img`, never symlinks. New test `test_orphan_cleanup_only_touches_generated_derivatives_in_assets_img` (hand-placed files, subfolders, symlinks, other asset folders, files beside `assets/`, a stray file in `content/`, and a file outside the output all survive; `content/` byte-identical).
`site/` rebuilt (builder.js and pricing page hash only).

**Results**
- pytest: 350 passed, 0 skipped, twice (341 + 9 new). Builds (normal and `--force`) byte-identical and equal to `site/`.
- Oracle (independent calculator vs pricing.js, regenerated from current config): 2,209,536 states, 0 mismatches, normalize diffs 0, extra checks OK.
- Live (headless Chrome 158, temporary profile, 1366 and 390 at DPR 2, nothing submitted): no-JS 0 backdrop requests / 0 bytes; first load 6 images, 0 backdrop; Gold = photo + banner only; step 3 = 23 (1366) / 15 (390) thumbnails, only -160/-320; 24 thumbnails cloned once and not duplicated after repeated visits. Cloning verified for every start (fresh load), back and forth between steps, switching between all starts, reset to package ($800, default photo, banner visible) and keyboard use of the picker (arrows cross tiers, focus follows selection). Banner hidden until its photo arrives, hidden when the photo fails. Reduced motion swaps instantly; normal motion crossfades. CLS with real taps through all steps: 390 = 0; 1366 = 0.007 (web-font swap), 0 with fonts blocked. Totals (all match the oracle): Gold $800, 5h $935, back to 4h $800, Gold + An Antique Love $890, Platinum + Green Screen $1000, Ready-Set-Booth + Barn Door $350, YOUR Booth + custom template $200, Build your own untouched $0, custom build $890, 6h own backdrop $435.
- README walkthrough (scratch copy, fake "Fake Test Wall"): works as written. Missing box/clip and not in NO_BANNER_IDS -> build fails; typo key -> build fails ("names unknown backdrop photo(s)"); portrait photo -> build passes, `test_backdrop_sources_are_landscape` fails (as step 5 says tests catch it); adding without updating the test lists -> 8 tests fail; changing a box regenerates the banner and removes the old-width files; removing the backdrop and rebuilding leaves 0 stale files.
- Logo wordmark derivatives: pixel-identical to the committed ones (max diff 0 at all 4 files); +44/+32 bytes each from the stamp; all far under 400 KiB.
- JS 9,584 + 15,539 = 25,123 B (28,672 budget).
- Screenshots: `/private/tmp/claude-501/s/994574292765/scratchpad/screens-cr3-recheck/`.

## Change request 4: builder refinements

**Status: CR4 complete; passed testing and review.**

**Files changed:** `site_build/render.py` (CTA class `start-card__cta` on the 6 card links; one `.builder-options--extras` container), `site_build/static/css/styles.css` (`html.js .start-card__cta { display: none !important; }`; 3 Extras grid rules), `site_build/static/js/pricing.js` (`backdropChoices` limited by the preset's `backdrop_level`), `site_build/static/js/builder.js` (`visibleTiers`, tier hiding in `renderOptions`, thumbnails unpacked only for visible options), `site_build/templates/pricing.html` (green-screen FAQ, owner-approved wording), `README.md`, tests (`pricing.test.cjs`, `builder.test.cjs`, `test_builder.py`, `test_site_extra.py`), `site/` rebuilt. Not touched: config.py, pricing.py, build.py, content/, scraper/.

**Sizes:** JS 25,790 B (budget 28,672); builder CSS block 10,506 B (12,288); `#builder-data` 6,992 B (8,192, unchanged).

**Tests:** pytest 357 passed (about 38 s); node 44 passed. Two builds byte-identical and equal to `site/`. The oracle (CR4-6.5) was not regenerated here; left to the Tester.

**Live check** (headless Chrome 158, temporary profile, own server on :8123, nothing submitted):
- CTAs, JS on (1366 and 390): all 6 `display: none`; Tab never lands on a CTA; no AX link named Free Consultation / Book Now inside `#step-start`; header, Summary and CTA band links go to `/get-in-touch/#book`, no target. JS off: all 6 visible, reachable by Tab, present in the AX tree.
- Extras at 390, 639, 640, 768, 900, 1024, 1366: 1 column at 390 and 639, 2 columns from 640; equal widths (within 0.5px), rows aligned, min height at least 49px; Tab order Filters, Live gallery, Slideshow, Screens, Virtual props, Survey at every width.
- **STOP: focus ring is clipped.** `.builder__viewport` (`overflow: hidden`) is flush with the options, so the outer 6px of the 3px ring plus 3px offset is clipped on the outer side: left edge for left-column options, right edge for right-column options, both sides at 390 and 639. This is measured at every width. Screenshot: `/private/tmp/claude-501/s/994574292765/scratchpad/screens-cr4/STOP-extras-focus-ring-clipped-1366.png` (also `extras-390.png`, `extras-640.png`, `extras-900.png`, `extras-1366.png`). The same flush edge applies to every other step's option grid, so it predates CR4. Viewport overflow was not changed.
- Backdrops per start: visible ids and tier titles match CR4-4.2 exactly for all 7 (4/10/17/24/25/24/25). "No backdrop" only for Build your own, "You provide the backdrop" for YOUR Booth. No checked hidden radio. Arrow keys at Gold visit only visible options and wrap. Ready-Set-Booth + Barn Door $350; YOUR Booth + Green Screen $250.
- Thumbnail requests: none before step 3. Bronze 3, Silver 9, Gold 16, Platinum 23, no out-of-tier request and no Platinum thumbnail for Gold; the counts are one below the visible total for some starts (a thumbnail not requested yet, likely lazy loading) and stay inside the limits. Bronze then Platinum on one page: Platinum thumbnails load after the switch. No-JS: 0 backdrop requests.
- Totals: Gold $800 (Gold package price); Gold at 5h $935 (Custom build: based on Gold); Platinum + Green Screen $1000 (package); Ready-Set-Booth + Barn Door $350; Build your own + 2h + Green Screen + Photo $300. Not checked in the browser: the visible backdrop count for Gold at 5h (my script measured it from a hidden step); the node tests cover it.
- Switching: Platinum + Green Screen, then Gold: $800 Gold package, stage Antique White Wood, live region "Total $800. You save $90 (about 10%) with the Gold package.", step 3 shows Bronze, Silver, Gold only, checked radio is Antique White Wood.
- CLS: 0 at 390 with JS on and off, and 0 at 1366 JS off. 1366 JS on: 0.083 from 5 shifts (the web-font swap pattern; the unmodified baseline bbd4d7c shows the same 5 shifts, total 0.102).
- Other screenshots in `/private/tmp/claude-501/s/994574292765/scratchpad/screens-cr4/`.

**Deviation:** the spec's `test_extras_grid` asks for no `order:` in the whole builder CSS block, but an existing unrelated rule (`.builder__total` on mobile) already uses `order:`. The test checks the extras rules only for `order:` and the whole block for `grid-auto-flow`.

## Testing: Change request 4

**Result: all checks passed. One real bug found and fixed (focus ring clipping). pytest 359 passed, node 44 passed. Two builds byte-identical and equal to `site/`.**

**Fix: focus rings clipped by `.builder__viewport` (pre-existing, found by the coder).** `site_build/static/css/styles.css`: `.builder__viewport { touch-action: pan-y; overflow: hidden; padding: 6px; margin: -6px; }` (6px = 3px ring + 3px offset; the negative margin keeps every option in place; `overflow: hidden` stays so the slide is still clipped). `site/` rebuilt. New test `test_builder.py::test_viewport_keeps_focus_rings_inside_the_clip`. CR4 addendum added to spec.md. Builder CSS block is under the 12,288 B budget.
- Before: 69 of 100 focusable controls clipped by 6px at 390 and 1366 (every step except the hours slider).
- After (every focusable control in steps 2 to 6, tested by focusing each one): 0 clipped at 390, 639, 640, 900 and 1366. Step 1 (slider) unchanged. Step 0 (start cards): card edges sit 6px inside the viewport clip at 639 and 1366 (card left 26 vs viewport 20, right 613 vs 619).
- Slide animation: mid-animation the entering step extends past the viewport edge while `document.scrollWidth` stays equal to the window width (390 and 1366), so it is still clipped and nothing overflows. No horizontal page overflow at any width or step.
- Screenshots: `/private/tmp/claude-501/s/994574292765/scratchpad/screens-cr4-test/` (`PRE-fix-step{3,5}-{390,1366}.png`, `POST-fix-step{3,5}-{390,639,640,900,1366}.png`, `RING-post-*`).

**Oracle (CR4-6.5), regenerated at `/private/tmp/claude-501/s/994574292765/scratchpad/oracle/`:** preset domain is the cumulative tier list only. Spec domain: 1,412,160 states, 0 mismatches (total and mode), 0 normalize diffs. Broader domain (custom also with untouched hours/backdrop/guest photos and empty capture): 1,619,136 states, 0 mismatches. Out-of-tier checks (209): every out-of-tier id on each preset normalizes to `backdrop: null`, `missing` includes `backdrop`, never package mode, even unnormalized; `own` on a package is ignored; `backdropChoices` exact for the 4 presets. `extra.cjs` updated for CR4 (gold choices, Gold with filters off at 5h is +$45): OK.

**Browser checks (own server :8791, Chrome 158 headless, nothing submitted):**
- Card CTAs: JS on, 6 `display: none`, 0 boxes, Tab never lands on one (1366 and 390), AX tree has only the header Book Now and CTA band Free Consultation. JS off, 6 visible, all tabbed onto, 8 AX links.
- Booking links (every page; JS / no JS), Book Now + Free Consultation: `/` 3+0 / 3+0; `/pricing/` 2+1 / 4+5; `/services/` 1+2 / 1+2; `/about-us/`, `/get-in-touch/`, `/404.html` 1+0 / 1+0. All go to `/get-in-touch/#book`, no `target` (FAQ link too).
- Extras at 390, 639, 640, 768, 900, 1024, 1366: 1 column up to 639, 2 from 640; equal widths; rows aligned; min height 49px or more; Tab order Filters, Live gallery, Slideshow, Screens, Virtual props, Survey at every width.
- Backdrops per start (ids exact, tiers shown): Bronze 4, Silver 10, Gold 17, Platinum 24, Build your own 25 (with No backdrop), Ready-Set-Booth 24, YOUR Booth 25 ("You provide the backdrop"). No checked hidden radio.
- Gold at 5h: exactly 17 backdrops, tiers bronze/silver/gold, $935 "Custom build: based on Gold". Arrow keys at Gold visit only the 17 and wrap.
- Thumbnails: no out-of-tier request at any start (Bronze 3, Silver 9, Gold 16, Platinum 23; one fewer than visible because the default Antique White Wood image was already loaded by the stage). Bronze then Platinum: 20 new thumbnails load after the switch, 7 of them Platinum. No JS: 0 backdrop requests.
- Start switching: Platinum + Green Screen $1000, then Gold: $800 Gold package price, live region "Total $800. You save $90 (about 10%) with the Gold package.", Gold shows Bronze/Silver/Gold only, Antique White Wood checked.
- FAQ green-screen paragraph matches the spec exactly in `site/pricing/index.html`; "in a custom build" absent. No "overlay" or "photo option" in visible text, alt or aria on any page, JS on or off.
- Totals: Gold $800; Gold at 5h $935; Platinum + Green Screen $1000 (package); Bronze $400 with 4 backdrops and no Silver+; Ready-Set-Booth + Barn Door $350; YOUR Booth + Green Screen $250; Build your own + 2h + Green Screen + Photo $300.
- CLS at 1366 with JS on: 0.007 (3 runs; one shift of 0.0069 on `.pricing-grid`), 0.000 with fonts blocked, so the shift is the web-font swap. 0 at 390 JS on and off, and at 1366 JS off. (The coder's 0.083 and 0.102 baseline was not reproduced; the cause, font swap, is confirmed.)
- Other screenshots: `backdrop-*-1366.png`, `total-*.png`, `switch-platinum-green-to-gold-1366.png`, `extras-390.png`, `extras-900.png` in the same folder.

### Tidy-up after CR4 review

- `site_build/tests/js/pricing.test.cjs` test 35: the loop now starts from each "from" preset (`startState(from)`, backdrop forced to green-screen), normalizes it with `start: to`, asserts the carried backdrop is null or valid for `to`, then asserts the `to` start state itself is independent of it.
- `site_build/tests/test_builder.py` `test_backdrop_tier_limit_hooks`: regex guard for `show(t, has(tiers, t.getAttribute('data-level')))` inside the `.backdrop-tier` loop. Verified it fails when `has` is negated.
- Stale "STOPPED" status line for CR4 replaced with "complete; passed testing and review".
- No production code or `site/` output changed. pytest 359 passed; node 44 passed.
