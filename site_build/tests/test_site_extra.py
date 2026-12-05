"""Additional behavior tests: links, srcset accuracy, 404, no-JS, ids, pricing vs content."""
import inspect
import json
import re
from pathlib import Path

import pytest
from PIL import Image

from site_build.build import build
from site_build.config import CONTENT_DIR, HONEYBOOK_PLACEMENT_ID, HONEYBOOK_URL, PAGES
from site_build.render import honeybook_embed_html
from site_build.tests.test_build import HTML, soup, visible_text

NAV_KEYS = {"pricing/index.html": "/pricing/", "services/index.html": "/services/",
            "about-us/index.html": "/about-us/", "get-in-touch/index.html": "/get-in-touch/"}


def test_external_links_https_and_safe(site_dirs):
    seen = 0
    for out in HTML:
        for a in soup(site_dirs, out).find_all("a", href=True):
            h = a["href"]
            if re.match(r"^[a-z][a-z0-9+.-]*:", h) and not h.startswith(("mailto:", "tel:")):
                seen += 1
                assert h.startswith("https://"), (out, h)
                assert a.get("target") == "_blank" and "noopener" in a["rel"], (out, h)
            elif h.startswith("//"):
                pytest.fail(f"protocol-relative link {h} on {out}")
    assert seen


def test_honeybook_and_social_present(site_dirs):
    site = json.loads((CONTENT_DIR / "site.json").read_text(encoding="utf-8"))
    hrefs = {a["href"] for a in soup(site_dirs, "index.html").find_all("a", href=True)}
    assert {site["social"]["instagram"], site["social"]["facebook"]} <= hrefs
    for out in HTML:
        has = HONEYBOOK_URL in {a["href"] for a in soup(site_dirs, out).find_all("a", href=True)}
        assert has == (out == "get-in-touch/index.html"), out


@pytest.mark.parametrize("out", HTML)
def test_nav_toggle_target_exists_and_one_current(site_dirs, out):
    s = soup(site_dirs, out)
    t = s.select_one(".nav-toggle")
    assert len(s.find_all(id=t["aria-controls"])) == 1
    assert len(s.select('[aria-current="page"]')) == (1 if out in NAV_KEYS else 0)
    ids = [e["id"] for e in s.find_all(id=True)]
    assert len(ids) == len(set(ids)), out


def test_nav_works_without_js(site_dirs):
    """Nav list is plain links in the HTML; JS-only hiding is gated by the .js class."""
    s = soup(site_dirs, "index.html")
    assert len(s.select("#site-nav a[href]")) == 4
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    assert ".js " in css or ".js." in css  # JS-dependent collapse is scoped
    head_js = [x for x in s.head.find_all("script") if not x.get("src")]
    assert any("classList.add('js')" in x.string for x in head_js)


def test_prices_match_content_snapshot(site_dirs):
    """Every price rendered on the pricing page must appear in the scraped content."""
    corpus = " ".join(p.read_text(encoding="utf-8", errors="ignore")
                      for p in CONTENT_DIR.rglob("*") if p.is_file()
                      and p.suffix in {".json", ".md", ".txt", ".html"})
    s = soup(site_dirs, "pricing/index.html")
    expected = {"bronze": 400, "silver": 600, "gold": 800, "platinum": 1000,
                "ready-set-booth": 250, "your-booth": 150}
    for pk, amt in expected.items():
        card = s.select_one(f'[data-package="{pk}"]')
        assert card.select_one(".price").get_text(strip=True) == f"${amt}"
        assert re.search(rf"\$\s?{amt:,}\b|\$\s?{amt}\b", corpus), (pk, amt)
    assert len(s.select("article[data-package]")) == 6


def test_srcset_widths_match_real_files(site_dirs):
    checked = 0
    for out in HTML:
        for el in soup(site_dirs, out).find_all(["img", "source"], attrs={"srcset": True}):
            for cand in el["srcset"].split(","):
                url, w = cand.split()
                if not url.startswith("/"):
                    continue
                assert w.endswith("w")
                f = site_dirs / url.lstrip("/")
                with Image.open(f) as im:
                    assert im.width == int(w[:-1]), (out, url, im.width, w)
                checked += 1
    assert checked > 20


def test_img_dims_match_src_aspect(site_dirs):
    for out in HTML:
        for img in soup(site_dirs, out).find_all("img", src=True):
            if not img["src"].startswith("/"):
                continue  # external HoneyBook pixel
            f = site_dirs / img["src"].split("?")[0].lstrip("/")
            with Image.open(f) as im:
                r = im.width / im.height
            assert abs(r - int(img["width"]) / int(img["height"])) < 0.02, (out, img["src"])


def test_404_page(site_dirs):
    s = soup(site_dirs, "404.html")
    assert "not found" in s.h1.get_text().lower()
    assert s.find("meta", attrs={"name": "robots"}) is None or \
        "noindex" in s.find("meta", attrs={"name": "robots"})["content"]
    assert any(a["href"] == "/" for a in s.select("main a[href]"))
    assert "404.html" not in (site_dirs / "sitemap.xml").read_text()


def test_assets_referenced_by_root_path(site_dirs):
    """404 can be served from any URL depth, so no relative asset references."""
    s = soup(site_dirs, "404.html")
    for tag, attr in (("link", "href"), ("script", "src"), ("img", "src")):
        for el in s.find_all(tag, attrs={attr: True}):
            v = el[attr]
            assert v.startswith(("/", "https://", "data:")), v


def test_all_pages_in_config_have_templates():
    assert {p.out for p in PAGES} == set(HTML)


def test_404_has_no_canonical_or_og_url_and_is_noindex(site_dirs):
    s = soup(site_dirs, "404.html")
    assert s.find("link", rel="canonical") is None
    assert s.find("meta", property="og:url") is None
    assert s.find("meta", attrs={"name": "robots"})["content"] == "noindex"


def test_other_pages_keep_canonical_and_og_url(site_dirs):
    for out in HTML:
        if out == "404.html":
            continue
        s = soup(site_dirs, out)
        assert s.find("link", rel="canonical") is not None, out
        assert s.find("meta", property="og:url") is not None, out


def test_header_logo_eager_without_fetchpriority(site_dirs):
    for out in HTML:
        img = soup(site_dirs, out).select_one(".site-logo img")
        assert img["loading"] == "eager", out
        assert img.get("fetchpriority") is None, out


def test_reveal_transform_does_not_override_featured_or_hover():
    from site_build.config import SITE_DIR  # noqa: F401
    from pathlib import Path
    css = (Path(__file__).resolve().parents[1] / "static/css/styles.css").read_text(encoding="utf-8")
    m = re.search(r"html\.js \[data-reveal\]\.is-visible\s*\{([^}]*)\}", css)
    assert m and "transform" not in re.sub(r"translate", "", m.group(1)), m and m.group(1)
    m = re.search(r"html\.js \[data-reveal\]\s*\{([^}]*)\}", css)
    assert not re.search(r"(?<![-\w])transform\s*:", m.group(1))
    assert ".price-card--featured { transform: scale" in css


BOOKING_TEXTS = {"book now", "free consultation"}


def _booking_anchors(site, out):
    return [a for a in soup(site, out).find_all("a", href=True) if visible_text(a) in BOOKING_TEXTS]


def test_booking_cta_counts(site_dirs):
    expected = {  # (book, consult, js_book, js_consult); the JS view drops the card CTAs hidden by CSS
        "index.html": (3, 0, 3, 0),
        "pricing/index.html": (4, 5, 2, 1),
        "services/index.html": (1, 2, 1, 2),
        "about-us/index.html": (1, 0, 1, 0),
        "get-in-touch/index.html": (1, 0, 1, 0),
        "404.html": (1, 0, 1, 0),
    }
    assert set(expected) == set(HTML)
    for out, (book, consult, js_book, js_consult) in expected.items():
        anchors = _booking_anchors(site_dirs, out)
        texts = [visible_text(a) for a in anchors]
        assert texts.count("book now") == book, out
        assert texts.count("free consultation") == consult, out
        js = [visible_text(a) for a in anchors if "start-card__cta" not in " ".join(a.get("class", []))]
        assert js.count("book now") == js_book, out
        assert js.count("free consultation") == js_consult, out
        has_cta = bool(soup(site_dirs, out).select(".start-card__cta"))
        assert has_cta == (out == "pricing/index.html"), out


def test_no_hardcoded_honeybook_in_templates():
    tdir = Path(__file__).resolve().parent.parent / "templates"
    files = list(tdir.glob("*.html"))
    assert files
    for f in files:
        assert "honeybook.com" not in f.read_text(encoding="utf-8"), f.name


BOOK_HREF = "/get-in-touch/#book"
BOOKING_LINK_TEXTS = {"book now", "free consultation", "book a free consultation", "instant book"}
PKG_DIR = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("out", HTML)
def test_booking_links_go_to_book_section(site_dirs, out):
    anchors = [a for a in soup(site_dirs, out).find_all("a", href=True)
               if visible_text(a) in BOOKING_LINK_TEXTS]
    assert anchors
    for a in anchors:
        assert a["href"] == BOOK_HREF, (out, a["href"])
        assert not a.has_attr("target"), (out, a)
        assert not any("new tab" in x.get_text() for x in a.select(".visually-hidden")), (out, a)


def test_faq_consultation_link(site_dirs):
    links = [a for a in soup(site_dirs, "pricing/index.html").find_all("a", href=True)
             if visible_text(a) == "book a free consultation"]
    assert len(links) == 1
    assert links[0]["href"] == BOOK_HREF


def test_book_section_embed(site_dirs):
    s = soup(site_dirs, "get-in-touch/index.html")
    assert len(s.find_all(id="book")) == 1
    book = s.find(id="book")
    div = book.find(class_=f"hb-p-{HONEYBOOK_PLACEMENT_ID}-1")
    assert div is not None
    scripts = [x for x in book.find_all("script")
               if not x.has_attr("src") and HONEYBOOK_PLACEMENT_ID in x.get_text()
               and "placement-controller.min.js" in x.get_text()]
    assert len(scripts) == 1
    order = list(book.descendants)
    assert order.index(div) < order.index(scripts[0])
    assert "__HB_PLACEMENT_ID__" not in (site_dirs / "get-in-touch/index.html").read_text(encoding="utf-8")


def test_honeybook_loader_only_on_contact_page(site_dirs):
    files = [site_dirs / p for p in HTML if p != "get-in-touch/index.html"]
    files += [site_dirs / "assets/js/main.js", site_dirs / "assets/css/styles.css"]
    for f in files:
        t = f.read_text(encoding="utf-8")
        for bad in ("placement-controller", "widget.honeybook.com", HONEYBOOK_PLACEMENT_ID):
            assert bad not in t, (f.name, bad)


def test_book_fallback(site_dirs):
    s = soup(site_dirs, "get-in-touch/index.html")
    book = s.find(id="book")
    fb = book.select_one("[data-hb-fallback]")
    assert fb is not None and not fb.has_attr("hidden")
    assert "Form not loading?" in " ".join(fb.get_text().split())
    assert fb.select_one('a[href="tel:+14692129004"]')
    assert fb.select_one('a[href="mailto:info@candidpixelsbooth.com"]')
    hb = fb.find("a", href=HONEYBOOK_URL)
    assert hb is not None and hb.get("target") == "_blank" and "noopener" in hb["rel"]
    assert fb.find("noscript")
    assert not book.has_attr("data-reveal") and not book.find(attrs={"data-reveal": True})


def test_no_mailto_form(site_dirs):
    s = soup(site_dirs, "get-in-touch/index.html")
    assert not s.find("form")
    assert not s.select_one("#inquiry-form") and not s.select_one("#contact-form")
    assert not [e for e in s.find_all(attrs={"action": True}) if e["action"].startswith("mailto:")]
    js = (site_dirs / "assets/js/main.js").read_text(encoding="utf-8")
    assert "inquiry-form" not in js
    assert "getElementById('book')" in js and "MutationObserver" in js


def test_placement_id_single_source():
    for f in PKG_DIR.rglob("*"):
        if not f.is_file() or "tests" in f.relative_to(PKG_DIR).parts or "__pycache__" in f.parts:
            continue
        if f.suffix not in {".py", ".html", ".css", ".js"}:
            continue
        has = HONEYBOOK_PLACEMENT_ID in f.read_text(encoding="utf-8")
        assert has == (f.name == "config.py"), f


def test_honeybook_embed_html_validates():
    with pytest.raises(ValueError):
        honeybook_embed_html("x<script>")
    out = honeybook_embed_html(HONEYBOOK_PLACEMENT_ID)
    assert HONEYBOOK_PLACEMENT_ID in out and "__HB_PLACEMENT_ID__" not in out


def test_build_signature():
    assert "form_endpoint" not in inspect.signature(build).parameters


@pytest.mark.parametrize("out", HTML)
def test_header_cta_goes_to_book(site_dirs, out):
    cta = soup(site_dirs, out).select_one("header .site-header__cta")
    assert cta is not None, out
    assert visible_text(cta) == "book now"
    assert cta["href"] == BOOK_HREF


def test_404_header_cta(site_dirs):
    ctas = [a for a in soup(site_dirs, "404.html").find_all("a", href=True)
            if visible_text(a) == "book now"]
    assert len(ctas) == 1 and ctas[0]["href"] == BOOK_HREF
    assert ctas[0].find_parent("header") is not None


def test_old_pricing_widget_only_in_contact_fallback(site_dirs):
    for out in HTML:
        for a in soup(site_dirs, out).find_all("a", href=True):
            if "honeybook.com" in a["href"]:
                assert out == "get-in-touch/index.html", (out, a["href"])
                assert a.find_parent(attrs={"data-hb-fallback": True}) is not None


def test_fallback_visible_without_js(site_dirs):
    """Static HTML must not hide the fallback; only JS may hide it once the form renders."""
    s = soup(site_dirs, "get-in-touch/index.html")
    fb = s.select_one("[data-hb-fallback]")
    assert fb is not None
    for el in [fb, *fb.parents]:
        if getattr(el, "attrs", None) is None:
            continue
        assert not el.has_attr("hidden"), el.name
        assert el.get("aria-hidden") != "true", el.name
        assert "hidden" not in (el.get("class") or []), el.name
        assert "display:none" not in (el.get("style") or "").replace(" ", ""), el.name
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    assert not re.search(r"hb-fallback[^{}]*\{[^}]*display\s*:\s*none", css)
    assert not re.search(r"\[data-hb-fallback\][^{}]*\{[^}]*display\s*:\s*none", css)
    assert fb.select_one('a[href="tel:+14692129004"]') and fb.select_one('a[href^="mailto:"]')
    assert fb.find("a", href=HONEYBOOK_URL)


def test_book_section_heading_and_focus_target(site_dirs):
    book = soup(site_dirs, "get-in-touch/index.html").find(id="book")
    assert book.get("tabindex") == "-1"
    assert book.get("aria-labelledby") == "book-title"
    assert book.find(id="book-title").get_text(strip=True) == "Request a Free Consultation"


def test_honeybook_embed_rejects_bad_ids():
    for bad in ("", "6211352c97353f0008c2f00", "6211352C97353F0008C2F009", "6211352c97353f0008c2f009\n", "{{x}}"):
        with pytest.raises(ValueError):
            honeybook_embed_html(bad)


def _media_blocks(css):
    """Yield (query, body) for each top-level @media block, using brace matching."""
    for m in re.finditer(r"@media\s*([^{]+)\{", css):
        depth, i = 1, m.end()
        while depth and i < len(css):
            depth += {"{": 1, "}": -1}.get(css[i], 0)
            i += 1
        yield m.group(1).strip(), css[m.end():i - 1]


def test_book_anchor_clears_tall_nojs_header():
    css = (PKG_DIR / "static/css/styles.css").read_text(encoding="utf-8")
    rule = r"html:not\(\.js\)\s+#book\s*\{([^}]*)\}"
    wrap = r"html:not\(\.js\)\s+\.site-nav-wrap"
    hits = [(q, b) for q, b in _media_blocks(css) if re.search(rule, b)]
    assert len(hits) == 1
    q, body = hits[0]
    assert q == "(max-width: 899.98px)"
    assert any(re.search(wrap, b) for qq, b in _media_blocks(css) if qq == q), \
        "must share the query where the no-JS nav wraps"
    val = re.search(r"scroll-margin-top\s*:\s*([\d.]+)rem", re.search(rule, body).group(1))
    assert val and float(val.group(1)) >= 9
    # Not applied outside the media query.
    outside = css.replace(body, "")
    assert not re.search(rule, outside)


def test_fallback_threshold_above_default_iframe_height():
    js = (PKG_DIR / "static/js/main.js").read_text(encoding="utf-8")
    m = re.search(r"var\s+HB_MIN_FORM_HEIGHT\s*=\s*(\d+)\s*;", js)
    assert m and int(m.group(1)) > 150
    assert "height > HB_MIN_FORM_HEIGHT" in js
    assert ">= 150" not in js


def test_fallback_hide_hands_off_focus():
    js = (PKG_DIR / "static/js/main.js").read_text(encoding="utf-8")
    i = js.index("fb.contains(document.activeElement)")
    j = js.index("fb.hidden = true")
    assert i < j
    assert "book.focus({ preventScroll: true })" in js[i:j]
