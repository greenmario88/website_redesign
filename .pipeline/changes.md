# Changes: Candid Pixels static site redesign

## Files created
- site_build/__init__.py, __main__.py (CLI), config.py, images.py (Pillow derivatives + favicons), render.py, build.py
- site_build/templates/{base,index,pricing,services,about-us,get-in-touch,404}.html
- site_build/static/css/styles.css, site_build/static/js/main.js
- site_build/tests/{__init__,conftest,test_build,test_images,test_contrast}.py
- site/** (generated, committed): 6 HTML pages, sitemap.xml, robots.txt, favicon.ico, assets/{css,js,img}

## Files modified
- requirements.txt: added `Pillow>=10`
- README.md: appended "## Website (site/)"

## Commands
- Build: `.venv/bin/python -m site_build` (`--force`, `--form-endpoint URL` / `FORM_ENDPOINT`)
- Preview: `python3 -m http.server 8000 -d site`
- Test: `.venv/bin/python -m pytest -q` (whole repo: 128 passed)

## Measurements
- site/ total about 2.8 MB; assets/img 66 files, 2.6 MB (budget 5 MB; every file under 400 KB).

## Decisions applied (from the owner's answers)
- FEATURED_LABEL = "Recommended" (Gold stays highlighted); photos matched by subject; trailing-slash URLs; mailto form; "5 packages" count dropped.

## Deviations
- build.py adds two extra context tokens, `featured_class` and `featured_ribbon`, so the Gold card omits ribbon and highlight at build time when the label is empty.
- Added a test (empty FEATURED_LABEL hides ribbon) beyond the spec list.
- Verified with curl (200 on all 5 pages, /pricing -> 301 /pricing/) and one headless Chrome desktop screenshot of the home page. Pricing, services, contact and mobile layouts were not screenshot-checked.

## Tester focus
- Mobile nav dropdown and no-JS nav; form mailto behavior; pricing grid at 640/1200px; reduced-motion; the services photo order.

## Testing
- Added site_build/tests/test_site_extra.py (31 tests across built and committed site): external links https + target/rel, HoneyBook and social links, nav-toggle aria-controls target exists, exactly one aria-current per page, unique ids, no-JS nav and mailto form action, prices vs content snapshot, srcset widths equal real file widths, img width/height aspect equals file, 404 page (noindex-or-absent, home link, root-relative assets, not in sitemap).
- Final: 159 passed (was 128).
- Visual (headless Chrome via CDP device emulation at 1366 and 390; plain --window-size=390 is unreliable because headless enforces a ~500px minimum): no horizontal overflow, no broken images, no clipped text, pricing grid 4-up desktop / stacked mobile fine, mobile menu opens (aria-expanded true, links visible, current page underlined) and Escape closes it. Reveal animations all complete after scrolling.
- Bug fixed: 404 page buttons were left-aligned under centered heading, and the footer floated above the viewport bottom on tall windows. CSS in styles.css (.page-404 rules); site/ rebuilt.
- Minor, not changed: hamburger icon does not morph to an X when open; fixed-position sticky header shows mid-page in full-page captures only (capture artifact).
- Screenshots: /private/tmp/claude-501/-Users-greenmario-claude-projects-website-redesign/fd003ffe-97eb-4276-ad81-625d1ad0dc90/scratchpad/screens/{home,pricing,services,about,contact,404}-{desktop,mobile}.png, menu-open-{home,pricing}-mobile.png, top-*-mobile.png

## Review fixes
All edits in `site_build/`; `site/` rebuilt.
1. Tier badges: `.tier-badge` now sits on a dark slate circular disc (#46566A, 84px, padding) so bronze, silver, gold and platinum are all clearly visible. (A light disc was tried first; the platinum trophy art is near-white and stayed invisible on it.)
2. Footer logo: cream circular backing in `.site-footer__logo img`.
3. Home about teaser: photo cropped 4/5 (`object-fit: cover`); added the content sentence (hyphenated "veteran-owned, husband-and-wife").
4. `.price-card h2` uses `clamp(1.15rem, 1.6vw, 1.5rem)`; names fit on one line at 1366px.
5. Reveal now uses opacity plus the independent `translate` property, so `transform` is no longer overridden. Gold scale(1.03) is confirmed by computed style in Chrome. Reduced-motion still disables motion.
6. 404: `base.html` takes `{{canonical_link}}` and `{{og_url_meta}}` tokens from `build.py`. For 404 they are omitted and replaced by `<meta name="robots" content="noindex">`. `test_build.py` no longer expects og:url on the 404 page.
7. `PictureUse.priority` field added (default True). `logo-header` sets it False, so the logo gets `loading="eager"` without fetchpriority.
8. `main.js`: mailto body is truncated at `MAX_BODY = 1800` with "[message shortened — please continue in your email]".
Tests added in `test_site_extra.py` (404 meta, other pages keep canonical, logo attrs, reveal CSS check, mailto truncation constant). 167 pass; build is deterministic.
Tester focus: the mailto truncation is only checked as a source-level test, not run in a browser. Screenshots are in the scratchpad `screens-fixed/`.

## HoneyBook change (booking links)

### What changed
- Templates: every Book Now / Free Consultation anchor now uses `href="{{honeybook_url}}" target="_blank" rel="noopener"` plus `<span class="visually-hidden"> (opens in a new tab)</span>`; classes and visible text unchanged. Files: `site_build/templates/base.html` (header CTA), `index.html` (hero, CTA band), `pricing.html` (4 tiers, custom package, FAQ "Book a free consultation"), `services.html` (header, closing CTA).
- `site_build/templates/get-in-touch.html`: form heading "Request a Free Consultation" -> "Send Us a Message" (decision C). No test asserted the old heading.
- Left as is: "Let's Talk" (about-us), Contact Us links, contact meta description, `HONEYBOOK_URL` (pricing-page widget URL).
- Tests: `test_build.py` adds `visible_text()` helper and `test_nav` now checks the header CTA by visible text and `href == HONEYBOOK_URL`. `test_site_extra.py` adds `test_booking_ctas_go_to_honeybook` (x6 pages), `test_booking_cta_counts`, `test_faq_consultation_link`, `test_no_hardcoded_honeybook_in_templates`, `test_contact_page_secondary_route`.
- `site/` rebuilt with `.venv/bin/python -m site_build`. Full suite: 186 passed.

### Live check of HONEYBOOK_URL (GET only, no submission)
- 2026-12-03T02:27:42Z (UTC)
- `curl -sS -L -o /dev/null --max-time 20 -A "Mozilla/5.0" -w "status=%{http_code} final_url=%{url_effective} redirects=%{num_redirects}\n" "https://www.honeybook.com/widget/candid_pixels_llc_212954/cf_id/627fcec37f43ed002a98cdb7"`
- Result: status=200, final_url unchanged (same URL), redirects=0.

### Contact-page embed finding (open question A)
- The live /get-in-touch embed (comp-l0a23i66) is an iframe to `https://www-candidpixelsbooth-com.filesusr.com/html/8c00e8_933f4c1b3c1227fa217d8a7e9a86624a.html` (found by rendering in headless Chrome with a temp profile, then fetching that URL with GET). It is a HoneyBook website-placement snippet: `<div class="hb-p-6211352c97353f0008c2f009-1">`, loaded via `widget.honeybook.com/.../placement-controller.min.js`, placement id `6211352c97353f0008c2f009`.
- This is NOT the pricing page's `cf_id/627fcec37f43ed002a98cdb7`. Two different HoneyBook forms: the contact-page placement (general inquiry) and the pricing widget (Instant Book). `HONEYBOOK_URL` was not changed; owner to choose. A placement id has no direct widget URL, so switching would need the owner to supply the matching HoneyBook widget URL or cf_id.
- Nothing was submitted.

## HoneyBook change 2 (contact-page embed)

Files modified: site_build/config.py (HONEYBOOK_PLACEMENT_ID; HONEYBOOK_URL kept as fallback only), site_build/render.py (HONEYBOOK_SNIPPET, honeybook_embed_html), site_build/build.py (honeybook_embed token; form plumbing and form_endpoint removed), site_build/__main__.py (--form-endpoint removed), templates base/index/pricing/services (14 CTAs -> /get-in-touch/#book, same tab, no new-tab span), templates/get-in-touch.html (#contact-form replaced with #book section + fallback), static/js/main.js (initForm removed, initBooking added), static/css/styles.css (form rules removed, #book/.hb-* rules added), tests/test_build.py and tests/test_site_extra.py, README.md, site/** rebuilt.

Snippet fetch: 2026-12-03 02:34:35 UTC, HTTP 200, sha256 0fb3d52895a7e24cba5637449a27581b0983e088dfb050c8364d4268d2ed4312. Matched recorded facts (placement id 6211352c97353f0008c2f009, loader placement-controller.min.js, div hb-p-<id>-1). Contained a pixel img (https://www.honeybook.com/p.png?pid=<id>), kept. Modifications: id -> __HB_PLACEMENT_ID__ placeholder, alt="" added to the img, indentation normalised. The loader already injects with t.async=!0, so no async change was needed.

OQ defaults applied: all six (mailto form removed; Instant Book cards and home teaser link to #book; "Book online" paragraph removed; pixel kept; heading "Request a Free Consultation"; localhost rendering noted below).

Live check (headless Chrome 158.0.8127.89, temp profile deleted, CDP device emulation, python http.server on :8000, nothing clicked or typed):
- Rendered on localhost: yes. The hb-p div gained a child; iframe src host public.honeybook.com (public_contact_form_app). [data-hb-embed] height 961px at 1366, 970px at 390.
- [data-hb-fallback] hidden: true at both widths.
- #book-title top vs header bottom (72px): 1366 -> 396, 390 -> 124. Not under the sticky header, so no scroll-margin-top was added.
- /pricing/ "Free Consultation" link: href http://localhost:8000/get-in-touch/#book; navigating to it landed on /get-in-touch/#book, #book focused, title top 368 (header bottom 72).
- No JS exceptions recorded.
- JS-off check (optional step 5) not run.
- Screenshots: /private/tmp/claude-501/-Users-greenmario-claude-projects-website-redesign/fd003ffe-97eb-4276-ad81-625d1ad0dc90/scratchpad/screens-honeybook/contact-book-1366.png, contact-book-390.png, pricing-to-book-1366.png

Tests: 112 passed (fresh build and committed site/). Two builds are byte-identical, and match site/.

Deviations: none from the spec. The unused HONEYBOOK_URL import was removed from test_build.py. The unused import in render.py was left alone. test_images_have_alt_and_dims needed no change (the pixel has alt="" and dimensions).

## Testing: HoneyBook booking

Independent audit (stdlib HTMLParser script over every site/**/*.html): 20 booking-text anchors on 6 pages (index 4 incl. "Instant Book", pricing 9 incl. FAQ "Book a free consultation", services 3, about-us 1, 404 1, get-in-touch 1). All Book Now, Free Consultation, Instant Book and "Book a free consultation" hrefs are exactly /get-in-touch/#book, same tab. No other booking CTA goes elsewhere. The only link to the old pricing widget (cf_id/627fcec37f43ed002a98cdb7) is the contact-page fallback line.

Tests added (site_build/tests/test_site_extra.py): test_header_cta_goes_to_book (x6 pages), test_404_header_cta, test_old_pricing_widget_only_in_contact_fallback, test_fallback_visible_without_js (no hidden attr, class, aria-hidden or inline display:none on fallback or ancestors; no CSS display:none rule), test_book_section_heading_and_focus_target, test_honeybook_embed_rejects_bad_ids, test_book_anchor_clears_tall_nojs_header. Full suite: 212 passed (190 before).

Live check (headless Chrome 158, temp profile, CDP device emulation, python http.server :8765, nothing typed or submitted): from /, /pricing/, /services/, /about-us/, /404.html at 1366px and /, /pricing/, /about-us/, /404.html at 390px, the first Book Now / Free Consultation href was followed. Each landed on /get-in-touch/#book, the HoneyBook iframe (public.honeybook.com/public_contact_form_app) loaded (953px high at 1366, 962px at 390), the fallback was hidden by JS, and the heading was clear of the sticky header (title top 268 vs header bottom 72 at 1366; 124 vs 72 at 390). JS-off contact page: fallback visible with tel, mailto and HoneyBook links, no iframe.

Bug found and fixed: with JS off at 390px the nav is always open, so the sticky header is about 148px tall and covered the top of the #book heading after the jump. Fix in styles.css: `html:not(.js) #book { scroll-margin-top: 10rem; }`. After the fix: heading top 284 vs header bottom 148. site/ rebuilt.

Screenshots: /private/tmp/claude-501/-Users-greenmario-claude-projects-website-redesign/fd003ffe-97eb-4276-ad81-625d1ad0dc90/scratchpad/screens-booking/ (the older contact-nojs-390.png and contact-nojs-390-fresh.png show the pre-fix overlap; contact-nojs-390-fixed.png is the fixed state).

## Review fixes (HoneyBook)

- `site_build/static/js/main.js`: fallback hide threshold is now the named constant `HB_MIN_FORM_HEIGHT = 400` with `height > HB_MIN_FORM_HEIGHT` (was `>= 150`, the default bare-iframe height). Before hiding, if `fb.contains(document.activeElement)`, focus moves to `#book` with `{ preventScroll: true }`.
- `site_build/static/css/styles.css`: `html:not(.js) #book { scroll-margin-top: 10rem; }` is now inside `@media (max-width: 899.98px)`, the query where the no-JS nav wraps. Desktop no-JS gets no extra gap.
- `.pipeline/spec.md`: updated the fallback-hide line, rationale and the "< 150px" edge case to match.
- Tests (`site_build/tests/test_site_extra.py`): `test_book_anchor_clears_tall_nojs_header` now checks the rule sits only inside that media query (and that the no-JS nav-wrap rule uses the same query); new `test_fallback_threshold_above_default_iframe_height` and `test_fallback_hide_hands_off_focus` (source checks, offline).
- Suite: 214 passed. Build into two scratch dirs: `diff -rq` against `site/` is empty (deterministic). `site/` rebuilt.
- Live check (headless Chrome 158, temp profile, free port, no input, server stopped): at 1366 on `/get-in-touch/#book`, HoneyBook iframe rendered with embed height 961px, fallback hidden (display none), `#book` focused. No-JS load: iframe absent, fallback visible, computed `scroll-margin-top` is 0px (no 10rem gap). The page is only 472px scrollable without the form, so the heading lands at 324px rather than at the top; it is clamped by the page end, not by a margin.
