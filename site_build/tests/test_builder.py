"""Pricing builder: config validation, markup, static tables, copy and image rules."""
import copy
import json
import re

import pytest
from bs4 import BeautifulSoup
from PIL import Image

from site_build import config, pricing
from site_build.config import MAX_IMAGE_FILE_BYTES, ROOT
from site_build.tests.test_build import HTML, soup  # noqa: F401  (site_dirs comes from conftest)

PAGE = "pricing/index.html"
STEP_ORDER = ["start", "hours", "backdrop", "capture", "guest-photos", "extras", "summary"]
TABLE = [  # CR3-2.5: (tier, id, display name, file)
    ("bronze", "antique-white-wood", "Antique White Wood", "AntiqueWhiteWood.jpg"),
    ("bronze", "elegant-lights-and-greenery", "Elegant Lights & Greenery", "ElegantLightsAndGreenery (1).jpg"),
    ("bronze", "gold-foil", "Gold Foil", "GoldFoil.jpg"),
    ("bronze", "red-rose-wall", "Red Rose Wall", "REDROSEWALL.jpg"),
    ("silver", "barn-door", "Barn Door", "BarnDoor.jpg"),
    ("silver", "earth-tone-portrait", "Earth Tone Portrait", "EarthTonePortrait.jpg"),
    ("silver", "emerald-watercolor", "Emerald Watercolor", "EmeraldWatercolor.jpg"),
    ("silver", "hedge", "Hedge", "Hedge.jpg"),
    ("silver", "light-rock-wall", "Light Rock Wall", "LIGHTROCKWALL.jpg"),
    ("silver", "old-brick-wall", "Old Brick Wall", "OldBrickWall.jpg"),
    ("gold", "blue-lights", "Blue Lights", "Pillow_BlueLights.jpg"),
    ("gold", "color-smoke", "Color Smoke", "COLORSMOKE.jpg"),
    ("gold", "floating-lights", "Floating Lights", "FloatingLights.jpg"),
    ("gold", "gold-light-bokeh", "Gold Light Bokeh", "GoldLightBokeh.jpg"),
    ("gold", "luxury-marble-swirl", "Luxury Marble Swirl", "LuxuryMarbleSwirl.jpg"),
    ("gold", "red-walkway", "Red Walkway", "RedWalkway.jpg"),
    ("gold", "sweet-dream-bokeh", "Sweet Dream Bokeh", "SWEETDREAMBOKEH.jpg"),
    ("platinum", "an-antique-love", "An Antique Love", "AnAntiqueLove.jpg"),
    ("platinum", "autumn-balloon-arch", "Autumn Balloon Arch", "AutumnBalloonArch (1).jpg"),
    ("platinum", "bohemian-wedding", "Bohemian Wedding", "BohemianWedding (1).jpg"),
    ("platinum", "firefly-wedding-arch", "Firefly Wedding Arch", "FIREFLYWEDDINGARCH (1).jpg"),
    ("platinum", "royal-blue-and-floral", "Royal Blue & Floral", "ROYALBLUEFLORAL.jpg"),
    ("platinum", "wedding-courtyard", "Wedding Courtyard", "WEDDING COURTYARD.jpg"),
    ("platinum", "green-screen", "Green Screen", "GreenScreen.jpg"),
]


def _bad(mutate, match=None):
    d = copy.deepcopy(config.BUILDER)
    mutate(d)
    with pytest.raises(ValueError, match=match):
        pricing.validate_builder(d, config.BACKDROP_LEVELS)


def _decls(css: str, selector: str) -> dict:
    """Declarations of the first rule whose selector list is exactly `selector` (outside @media)."""
    m = re.search(r"^\s*" + re.escape(selector) + r"\s*\{([^}]*)\}", css, re.M)
    assert m, selector
    pairs = (x.split(":", 1) for x in m.group(1).split(";") if ":" in x)
    return {k.strip(): v.strip() for k, v in pairs}


def _inner(el):
    """Contents of an element's <template> (soupsieve's CSS selectors do not look inside templates)."""
    t = el.find("template")
    assert t is not None
    return BeautifulSoup("".join(str(c) for c in t.contents), "html.parser")


def _preset(d, pid):
    return next(p for p in d["presets"] if p["id"] == pid)


def _inst(d, iid):
    return next(p for p in d["instant"] if p["id"] == iid)


# ---- data and logic ----
def test_builder_data_roundtrip(site_dirs):
    el = soup(site_dirs, PAGE).find("script", id="builder-data")
    assert el["type"] == "application/json"
    assert json.loads(el.string) == config.BUILDER
    assert json.loads(el.string)["levels"] == config.BACKDROP_LEVELS
    assert len(el.string.encode()) <= 8192


def test_own_backdrop_starts():
    assert config.BUILDER["own_backdrop_starts"] == ["custom", "your-booth"]


def test_validate_passes_on_real_config():
    pricing.validate_builder(config.BUILDER, config.BACKDROP_LEVELS)


@pytest.mark.parametrize("mutate", [
    lambda d: _preset(d, "bronze")["state"]["photo"].append("hologram"),
    lambda d: _preset(d, "bronze")["state"].update(
        backdrop=next(b["id"] for b in d["backdrops"] if b["level"] == "gold")),
    lambda d: _preset(d, "gold")["state"].update(backdrop="own"),
    lambda d: _inst(d, "ready-set-booth")["state"].update(backdrop="own"),
    lambda d: d["own_backdrop_starts"].append("gold"),
    lambda d: d["own_backdrop_starts"].append("ready-set-booth"),
    lambda d: d["extras"][1].update(price=-1),
    lambda d: d["hours"]["tiers"][1].update(first=5),
    lambda d: d["custom_start"].update(hours=3),
    lambda d: d["custom_start"].update(overlay="own"),
    lambda d: _preset(d, "silver")["state"].update(photo=[]),
    lambda d: _inst(d, "your-booth")["state"].update(overlay="none"),
    lambda d: next(b for b in d["backdrops"] if b["id"] == "own").update(price=10),
    lambda d: d["backdrops"][1].update(id="Bad Id"),
    lambda d: d["backdrops"][1].update(banner=[50, 90, 40, 100]),   # x0 >= x1
    lambda d: d["backdrops"][1].update(banner=[10, 95, 90, 95]),    # y0 >= y1
    lambda d: d["backdrops"][1].update(banner=[-1, 90, 100, 100]),  # outside 0..100
    lambda d: d["backdrops"][1].update(banner=[0, 90, 100, 101]),
    lambda d: d["backdrops"][1].update(banner=[0, 90, 100]),        # not four numbers
    lambda d: d["backdrops"][0].update(banner=[0, 90, 100, 100]),   # "own" has no photo
    lambda d: d["backdrops"][1].pop("banner"),
    lambda d: d["backdrops"][1].update(banner=[20, 91.6, 99, 100]),   # must reach the bottom-right corner
    lambda d: d["backdrops"][1].update(banner=[20, 91.6, 100, 99]),
    lambda d: _preset(d, "gold")["state"].update(hours=9),
    lambda d: d["backdrops"].append(dict(d["backdrops"][0])),
    lambda d: d["backdrops"][0].update(level="diamond"),
    lambda d: d["extras"][0].update(price=1.5),
    lambda d: _inst(d, "your-booth")["included"].update(overlay="ghost"),
    lambda d: d.update(levels=["bronze", "silver"]),
    lambda d: _preset(d, "gold")["state"].update(backdrop="green-screen"),
    lambda d: _preset(d, "silver").update(backdrop_level="diamond"),
    lambda d: _inst(d, "ready-set-booth")["included"].update(backdrop_level="diamond"),
])
def test_validate_rejects(mutate):
    _bad(mutate)


def test_backdrop_level_must_be_used_by_a_backdrop():
    """Moving every silver backdrop to gold leaves Silver with no backdrop at its level. Without validation
    Silver's pristine price would silently change; it must fail instead (pure Python, no node needed)."""
    def silver_to_gold(d):
        for b in d["backdrops"]:
            if b["level"] == "silver":
                b["level"] = "gold"
    _bad(silver_to_gold, "silver")
    # an instant entry's included level must also be used by some backdrop
    def only_bronze(d):
        for b in d["backdrops"]:
            if b["level"] == "bronze":
                b["level"] = "silver"
    _bad(only_bronze, "no backdrop uses level")


def test_hours_price():
    assert [pricing.hours_price(config.BUILDER, h) for h in (2, 3, 4, 5, 6)] == [200, 300, 345, 390, 435]
    for h in (1, 7):
        with pytest.raises(ValueError):
            pricing.hours_price(config.BUILDER, h)


def test_max_custom_total():
    assert pricing.max_custom_total(config.BUILDER) == 1200


def test_builder_json_escapes_script_end():
    d = copy.deepcopy(config.BUILDER)
    d["extras"][0]["label"] = "</script>"
    assert "</" not in pricing.builder_json(d)


# ---- markup ----
def test_build_section_always_shown_and_js_only_parts(site_dirs):
    """No `hidden` (no layout jump) and no `#build[data-builder]` display rule: the cards show without JS."""
    s = soup(site_dirs, PAGE)
    assert not s.find(id="build").has_attr("hidden")
    assert s.find(id="build").has_attr("data-builder")
    assert "classList.add('js')" in str(s.find("head"))
    for i in ("packages", "instant-book", "a-la-carte"):
        assert s.find(id=i) is None, i
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    assert "#build[data-builder]" not in css
    m = re.search(r"html:not\(\.js\) \.js-only[^{]*\{([^}]*)\}", css)
    assert m and "display: none" in m.group(1)
    for sel in (".builder__stage", "nav[aria-label='Builder steps']", ".builder__progress", ".builder__nav",
                ".start-custom", "#step-start-legend"):
        assert "js-only" in s.select_one("#build " + sel)["class"], sel
    js = (site_dirs / "assets/js/builder.js").read_text(encoding="utf-8")
    assert "root.hidden" not in js


def test_head_has_no_blank_lines(site_dirs):
    for p in HTML:
        head = (site_dirs / p).read_text(encoding="utf-8").split("</head>")[0]
        assert "\n\n" not in head, p


def test_steps(site_dirs):
    s = soup(site_dirs, PAGE)
    fs = s.select("#build fieldset.builder-step")
    assert [f["data-step"] for f in fs] == STEP_ORDER
    assert all(f.find("legend") for f in fs)
    assert [f.find("legend")["id"] for f in fs] == [f"step-{x}-legend" for x in STEP_ORDER]
    assert [f["id"] for f in fs] == [f"step-{x}" for x in STEP_ORDER]
    assert [f.has_attr("hidden") for f in fs] == [False] + [True] * 6
    nav = s.select("nav[aria-label='Builder steps'] ol.builder-steps button[data-goto]")
    assert len(nav) == 7
    assert len([b for b in nav if b.get("aria-current") == "step"]) == 1
    assert s.select_one("#build .builder__progress").get_text(strip=True) == "Step 1 of 7"


def test_no_prechecked_inputs_and_unique_ids(site_dirs):
    s = soup(site_dirs, PAGE)
    assert not [i for i in s.select("#build input") if i.has_attr("checked")]
    ids = [e["id"] for e in s.select("[id]")]
    assert len(ids) == len(set(ids))
    names = {i["name"] for i in s.select("#build input")}
    assert names == {"start", "hours", "backdrop", "overlay", "photo", "filters", "extras"}
    for i in s.select("#build input"):
        if i["name"] == "start" and "start-card__input" in (i.get("class") or []):
            continue
        if i["name"] == "hours":
            continue
        assert i.find_parent("label", class_="builder-option"), i
    sw = s.select_one("input[name=filters]")
    assert sw["role"] == "switch" and sw.find_parent(id="step-extras")
    assert len(s.select("#step-capture input[name=photo]")) == 4 == len(s.select("input[name=photo]"))
    hours = s.select("input[name=hours]")
    assert len(hours) == 1
    h = hours[0]
    assert (h["type"], h["min"], h["max"], h["step"]) == ("range", "2", "6", "1")
    assert h["aria-labelledby"] == "step-hours-legend" and h["aria-valuetext"].strip()
    ov = s.select("#step-guest-photos input[name=overlay]")
    assert len(ov) == 4 == len(s.select("input[name=overlay]"))
    assert [i.find_parent("label").select_one(".builder-option__name").get_text() for i in ov] == [
        "Standard Template", "Custom Photo Template", "None", "You Provide"]
    assert len(s.select(".hours-slider__ticks li")) == 5


def test_live_region_and_need(site_dirs):
    s = soup(site_dirs, PAGE)
    live = s.find(id="builder-live")
    assert live["aria-live"] == "polite" and live["aria-atomic"] == "true"
    assert s.find(id="builder-need")
    assert s.select_one("[data-next]")["aria-describedby"] == "builder-need"
    assert s.select_one(".builder__form").has_attr("novalidate")


def test_backdrop_options(site_dirs):
    s = soup(site_dirs, PAGE)
    inputs = s.select("input[name=backdrop]")
    assert len(inputs) == 25
    own = [i for i in inputs if i["value"] == "own"]
    assert len(own) == 1
    assert own[0].find_parent("label").select_one(".builder-option__name").get_text() == \
        "No backdrop (I'll provide my own)"
    tiers = s.select("#step-backdrop .backdrop-tier[data-level]")
    assert [t["data-level"] for t in tiers] == config.BACKDROP_LEVELS
    assert [t.select_one(".backdrop-tier__title").get_text(" ", strip=True) for t in tiers] == [
        "Bronze", "Silver", "Gold", "Platinum"]
    for t in tiers:
        rows = [r for r in TABLE if r[0] == t["data-level"]]
        labels = t.select("label.builder-option--thumb")
        assert [lb.find("input")["value"] for lb in labels] == [r[1] for r in rows]
        assert [lb.select_one(".builder-option__name").get_text() for lb in labels] == [r[2] for r in rows]
        for lb in labels:
            img = _inner(lb).select_one("img.backdrop-thumb__img")
            assert img is not None and img["alt"] == "" and img["loading"] == "lazy"
    assert tiers[-1].select("label.builder-option--thumb input")[-1]["value"] == "green-screen"
    assert "(placeholder)" not in (site_dirs / PAGE).read_text(encoding="utf-8")
    assert {e["data-swatch"] for e in s.select("#build [data-swatch]")} == {"own", "none"}


def test_stage_photos(site_dirs):
    s = soup(site_dirs, PAGE)
    frame = s.select_one("#build .stage__frame")
    photos = frame.select(".stage__photo[data-backdrop]")
    assert [p["data-backdrop"] for p in photos] == [r[1] for r in TABLE]
    assert all(p.has_attr("hidden") for p in photos)
    for p in photos:
        img = p.find("img")
        assert img["loading"] == "eager"  # only ever cloned out of the <template> when needed
        assert img["alt"] == config.BACKDROP_PHOTOS[p["data-backdrop"]]["alt"]
    assert frame.select_one("img.stage__booth")["loading"] == "eager"
    cap = s.select_one("#build .stage__caption")
    assert cap.parent["class"] == ["stage"] and not cap.find_parent(class_="stage__frame")


def test_backdrop_sources():
    import hashlib
    d = ROOT / "content/vendor/backdrops"
    for b in config.BUILDER["backdrops"]:
        if b["level"] is None:
            assert b["id"] not in config.BACKDROP_PHOTOS and f"backdrop-{b['id']}" not in config.IMAGES
            continue
        src = config.IMAGES[f"backdrop-{b['id']}"]
        assert config.BACKDROP_PHOTOS[b["id"]]["file"] == src.file.split("/", 1)[1]
        assert src.crop is None and (d / src.file.split("/", 1)[1]).is_file()
    assert list(config.BACKDROP_PHOTOS) == [r[1] for r in TABLE]
    assert [(b["level"], b["id"], b["label"]) for b in config.BUILDER["backdrops"] if b["level"]] == \
        [r[:3] for r in TABLE]
    assert [config.BACKDROP_PHOTOS[r[1]]["file"] for r in TABLE] == [r[3] for r in TABLE]
    md = (d / "SOURCE.md").read_text(encoding="utf-8")
    assert "permission to publish" in md
    rows = [ln.strip("| ").split(" | ") for ln in md.splitlines() if ln.startswith("| ") and ".jpg" in ln]
    assert len(rows) == 24
    for name, _rel, size, _px, mode, digest in rows:
        data = (d / name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == digest.strip(" |") and len(data) == int(size) and mode == "RGB"


def test_backdrop_image_budgets(site_dirs):
    files = list((site_dirs / "assets/img").glob("backdrop-*"))
    assert sum(f.stat().st_size for f in files) <= config.BACKDROP_IMAGE_BUDGET_BYTES
    thumbs = [f for f in files if re.search(r"-(160|320)\.", f.name) and "-banner-" not in f.name]
    assert len(thumbs) == 24 * 4
    assert all(f.stat().st_size <= config.BACKDROP_THUMB_MAX_BYTES for f in thumbs)
    assert all(f.stat().st_size < MAX_IMAGE_FILE_BYTES for f in files)


# Photos whose printed banner is at the top left and never meets the booth: no banner layer.
# (Independent copy of config.NO_BANNER_IDS, so changing the config list needs a conscious test change.)
NO_BANNER = {"autumn-balloon-arch", "bohemian-wedding", "elegant-lights-and-greenery", "emerald-watercolor",
             "firefly-wedding-arch", "sweet-dream-bokeh"}


def test_budget_values():
    assert config.IMAGE_BUDGET_BYTES == 16 * 1024 * 1024
    assert config.BACKDROP_IMAGE_BUDGET_BYTES == 12 * 1024 * 1024


def test_no_banner_list_matches_config():
    assert set(config.NO_BANNER_IDS) == NO_BANNER


def test_backdrop_images_are_lazy_templates(site_dirs):
    """No backdrop image is in the live DOM: stage photos+banners and thumbnails sit inside <template>s."""
    s = soup(site_dirs, PAGE)
    imgs = [i for i in s.find_all("img") if "backdrop-" in (i.get("src") or "")]
    assert len(imgs) == 24 + 24 + 18  # thumbs + stage photos + banners
    assert all(i.find_parent("template") for i in imgs)
    assert len([p for p in s.select(".stage__photo") if p.find("template")]) == 24
    assert len([t for t in s.select(".backdrop-thumb") if t.find("template")]) == 24
    live = re.sub(r"<template>.*?</template>", "", (site_dirs / PAGE).read_text(encoding="utf-8"), flags=re.S)
    assert "assets/img/backdrop-" not in live  # also covers preloads and srcsets


def test_builder_js_unpacks_templates(site_dirs):
    js = (site_dirs / "assets/js/builder.js").read_text(encoding="utf-8")
    assert "content.cloneNode(true)" in js and "'.stage__photo-img'" in js and "is-ready" in js
    assert "if (IDS[i] === 'backdrop')" in js
    # a photo that fails to load must never reveal its banner: no error handler marks it ready, and an
    # already-"complete" image only counts when it has pixels (a failed image is complete with naturalWidth 0)
    fill = js[js.index("function fill"):js.index("function renderStage")]
    assert "'error'" not in fill and "im.naturalWidth > 0" in fill
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    assert ".stage__art:not(.is-ready) .stage__banner" in css  # banner never shows before its photo


def test_banner_tables_match_photo_ids():
    pricing.validate_backdrop_photos(config.BACKDROP_PHOTOS, config.BANNER_BOXES, config.BANNER_CLIPS,
                                     config.NO_BANNER_IDS)
    assert set(config.BANNER_BOXES) <= set(config.BACKDROP_PHOTOS)
    assert set(config.BANNER_CLIPS) == set(config.BANNER_BOXES)
    assert set(config.BANNER_BOXES) | set(config.NO_BANNER_IDS) == set(config.BACKDROP_PHOTOS)


@pytest.mark.parametrize("mut", [
    lambda p, b, c, n: b.update({"gold-fool": [10, 91.6, 100, 100]}),    # typo key in boxes
    lambda p, b, c, n: c.update({"gold-fool": "polygon(0 100%,10% 0,100% 0,100% 100%)"}),
    lambda p, b, c, n: b.pop("hedge"),                                      # bottom banner without a box
    lambda p, b, c, n: c.pop("hedge"),
    lambda p, b, c, n: (b.pop("hedge"), c.pop("hedge")),                    # neither box nor NO_BANNER entry
    lambda p, b, c, n: n.add("hedge"),                                      # both a box and NO_BANNER
    lambda p, b, c, n: n.add("not-a-photo"),
])
def test_backdrop_photo_tables_validation(mut):
    p, b, c, n = (copy.deepcopy(config.BACKDROP_PHOTOS), copy.deepcopy(config.BANNER_BOXES),
                  copy.deepcopy(config.BANNER_CLIPS), set(config.NO_BANNER_IDS))
    mut(p, b, c, n)
    with pytest.raises(ValueError):
        pricing.validate_backdrop_photos(p, b, c, n)


def test_backdrop_sources_are_landscape():
    """The banner box and stage layout assume width >= height for every backdrop photo."""
    for bid, bp in config.BACKDROP_PHOTOS.items():
        with Image.open(ROOT / "content/vendor/backdrops" / bp["file"]) as im:
            assert im.width >= im.height, bid


def test_banner_boxes_in_config():
    for b in config.BUILDER["backdrops"]:
        if b["level"] is None or b["id"] in NO_BANNER:
            assert b["banner"] is None, b["id"]
        else:
            x0, y0, x1, y1 = b["banner"]
            assert 0 <= x0 < x1 <= 100 and 0 <= y0 < y1 <= 100, b["id"]
            assert x1 == 100 and y1 == 100 and 85 < y0 < 95 and x0 < 50, b["id"]  # bottom strip, runs to the right edge
    assert len([b for b in config.BUILDER["backdrops"] if b["banner"]]) == 18


def test_banner_derivatives_match_box(site_dirs):
    img = site_dirs / "assets/img"
    for b in config.BUILDER["backdrops"]:
        if not b["banner"]:
            assert not list(img.glob(f"backdrop-banner-{b['id']}-*")), b["id"]
            continue
        x0, y0, x1, y1 = b["banner"]
        src = config.IMAGES[f"backdrop-{b['id']}"]
        W, H = Image.open(ROOT / "content/vendor" / src.file).size
        for w in src.widths:
            th = round(H * w / W)
            exp = (round(x1 * w / 100) - round(x0 * w / 100), round(y1 * th / 100) - round(y0 * th / 100))
            for ext in ("jpg", "webp"):
                f = img / f"backdrop-banner-{b['id']}-{exp[0]}.{ext}"
                assert f.is_file(), f.name
                assert Image.open(f).size == exp, f.name
                assert f.stat().st_size < MAX_IMAGE_FILE_BYTES


def test_banner_layer_markup_and_order(site_dirs):
    s = soup(site_dirs, PAGE)
    for b in config.BUILDER["backdrops"]:
        if b["level"] is None:
            continue
        ph = _inner(s.select_one(f'.stage__photo[data-backdrop="{b["id"]}"]'))
        art = ph.select_one(".stage__art")
        layer = ph.select_one(".stage__banner")
        if not b["banner"]:
            assert layer is None, b["id"]
            continue
        x0, y0, x1, y1 = b["banner"]
        assert layer.parent is art and layer.has_attr("aria-hidden")
        kids = [c for c in art.children if getattr(c, "name", None)]
        assert kids[0].name == "picture" and kids[-1] is layer  # photo first, banner after it
        st = dict(x.split(":") for x in layer["style"].split(";"))
        assert [float(st[k].rstrip("%")) for k in ("left", "top", "width", "height")] == \
            [x0, y0, round(x1 - x0, 1), round(y1 - y0, 1)]
        img = layer.find("img")
        assert img["alt"] == "" and img["loading"] == "eager" and "banner" in img["src"]
    # the banner is above the booth, which is above the photo (own stacking context: z-index only)
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    z = lambda sel: int(re.search(re.escape(sel) + r" \{[^}]*z-index: (\d+)", css).group(1))  # noqa: E731
    assert z(".stage__banner") > z(".stage__frame > picture") > z(".stage__photo-img")
    assert _decls(css, ".stage__frame")["isolation"] == "isolate"


def test_start_options_and_ribbon(site_dirs):
    s = soup(site_dirs, PAGE)
    starts = [i["value"] for i in s.select("#step-start input[name=start]")]
    assert starts == ["custom", "bronze", "silver", "gold", "platinum", "ready-set-booth", "your-booth"]
    rib = s.select_one("#step-start .price-card__ribbon")
    assert rib.get_text() == config.FEATURED_LABEL and rib.find_parent("article")["data-package"] == "gold"
    assert not s.select('a[href="#packages"]')
    assert not s.select("#build [data-reveal]")


def test_cards_in_step_one(site_dirs):
    s = soup(site_dirs, PAGE)
    cards = s.select("article.price-card[data-package]")
    assert len(cards) == 6 and all(c.find_parent(id="step-start") for c in cards)
    for c in cards:
        inp = c.select_one("input[name=start]")
        assert inp["value"] == c["data-package"]
        assert c.select_one("h3 label")["for"] == inp["id"]
        tg = c.select_one('.start-card__toggle[aria-expanded="false"]')
        det = s.find(id=tg["aria-controls"])
        assert det is not None and "start-card__details" in det["class"] and det.select_one("ul.feature-list")
        assert det.find_parent("article") is c
    assert "Every booth includes photos delivered by email or text." in s.find(id="step-start").get_text()


def test_summary_step(site_dirs):
    s = soup(site_dirs, PAGE)
    book = s.select_one("#step-summary a.btn--primary")
    assert book["href"] == "/get-in-touch/#book" and not book.has_attr("target")
    assert s.select_one("#step-summary button[data-copy]")
    assert s.find(id="builder-copy-text").name == "textarea"
    assert s.find(id="builder-copy-status")["role"] == "status"


# ---- cards ----
def test_no_alacarte_table(site_dirs):
    s = soup(site_dirs, PAGE)
    assert not s.select("table.price-table")
    assert not [h for h in s.select("h2, h3") if "carte prices" in h.get_text().lower()]


def test_cards(site_dirs):
    s = soup(site_dirs, PAGE)
    prices = {a["data-package"]: a.select_one(".price").get_text() for a in s.select("article[data-package]")}
    assert prices == {"bronze": "$400", "silver": "$600", "gold": "$800", "platinum": "$1000",
                      "ready-set-booth": "$250", "your-booth": "$150"}

    def txt(pid):
        return s.select_one(f'[data-package="{pid}"]').get_text(" ")

    assert "Choice of 4 Bronze Level Backdrops" in txt("bronze") and "Standard Template" in txt("bronze")
    assert "Standard Template" in txt("silver")
    assert "All 6 Filters" in s.select('[data-package="silver"] li > ul')[-1].get_text()
    for t in ("Choice of Gold or Below Level Backdrop", "Custom Photo Template", "(Smart TV must be Available)"):
        assert t in txt("gold")
    assert "Custom Photo Template" in txt("platinum")
    assert "Choice of any Bronze Level Backdrop" in txt("ready-set-booth")
    assert "Standard Template (name on photo)" in txt("ready-set-booth")
    assert "Your own photo template" in txt("your-booth")
    for c in s.select("article[data-package]"):
        if c.select("li > ul"):
            assert any(li.find(string=True).strip().startswith("Capture Types:") for li in c.select("li")
                       if li.find("ul")) or c["data-package"] == "your-booth"
    raw = (site_dirs / PAGE).read_text(encoding="utf-8")
    assert "Choice of 2" not in raw and "Choice Between 2" not in raw


def test_renamed_wording(site_dirs):
    text = soup(site_dirs, PAGE).get_text(" ").lower()
    assert "overlay" not in text and "photo option" not in text


# ---- copy ----
def test_no_lighting_or_old_copy(site_dirs):
    for out in HTML:
        raw = (site_dirs / out).read_text(encoding="utf-8").lower()
        assert "lighting" not in raw, out
    assert "Choice of 1-2" not in (site_dirs / PAGE).read_text(encoding="utf-8")


def test_faq_updates(site_dirs):
    faq = soup(site_dirs, PAGE).find(id="faq").get_text(" ")
    for t in ("2 to 6 hours", "$45 per extra hour", "adds $100", "Use the builder above", "photo template",
              "What capture types are there?"):
        assert t in faq, t
    assert ("It is included in the Platinum package, and it costs $100 when you build your own or choose it "
            "for a Ready-Set-Booth or YOUR Booth.") in faq
    assert "in a custom build" not in faq


def test_card_ctas_hidden_with_js_shown_without(site_dirs):
    s = soup(site_dirs, PAGE)
    ctas = s.select("#step-start .start-card__cta")
    assert len(ctas) == 6
    for a in ctas:
        assert a.name == "a" and a.parent.name == "article" and "start-card" in a.parent["class"]
        assert a["href"] == "/get-in-touch/#book"
        for attr in ("target", "aria-hidden", "tabindex"):
            assert not a.has_attr(attr), attr
    assert len(config.PACKAGE_CARDS) == 4
    for a in ctas[:4]:
        assert a.get_text(strip=True) == "Free Consultation" and "btn--secondary" in a["class"]
    for a in ctas[4:]:
        assert a.get_text(strip=True) == "Book Now" and "btn--primary" in a["class"]
    others = (s.select(".site-header a.btn--primary") + s.select("#step-summary a.btn--primary")
              + s.select(".cta-band a")
              + [a for a in s.find_all("a", href=True) if a.get_text(strip=True) == "Book a free consultation"])
    assert others
    for a in others:
        assert "start-card__cta" not in a.get("class", [])
    assert len([a for a in s.find_all("a") if "start-card__cta" in a.get("class", [])]) == 6
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    m = re.search(r"html\.js \.start-card__cta\s*\{([^}]*)\}", css)
    assert m and "display: none !important" in m.group(1)
    assert css.count("start-card__cta") == 1
    nojs = re.search(r"html:not\(\.js\) \.js-only[^{]*\{", css).group(0)
    assert "start-card__cta" not in nojs


def test_extras_grid(site_dirs):
    s = soup(site_dirs, PAGE)
    boxes = s.select("#step-extras .builder-options")
    assert len(boxes) == 1
    box = boxes[0]
    assert box["class"] == ["builder-options", "builder-options--extras"]
    opts = box.find_all("label", class_="builder-option", recursive=False)
    assert [o.find("input")["value"] for o in opts] == ["on"] + [e["id"] for e in config.BUILDER["extras"]]
    assert opts[0].find("input").get("role") == "switch"
    inc = s.select_one("#step-extras .builder-included")
    assert inc is not None and box not in inc.parents
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    block = css[css.index("/* Builder */"):css.index("/* Motion */")]
    assert _decls(block, ".builder-options--extras")["align-items"] == "stretch"
    assert re.search(r"@media \(min-width: 640px\) \{ \.builder-options--extras \{ grid-template-columns: "
                     r"repeat\(2, minmax\(0, 1fr\)\); \}", block)
    assert _decls(block, ".builder-options")["grid-template-columns"] == "1fr"
    assert _decls(block, ".builder-option")["min-height"] == "44px"
    # The spec asks for no `order:` in the whole block, but an unrelated existing rule (.builder__total, mobile
    # sticky bar) already uses `order:`. The check is therefore scoped to the extras rules (reported as a deviation).
    extras_rules = "\n".join(ln for ln in block.splitlines() if "builder-options--extras" in ln)
    assert extras_rules and "grid-auto-flow" not in block and "order:" not in extras_rules


def test_viewport_keeps_focus_rings_inside_the_clip(site_dirs):
    """The viewport clips the step slide (overflow hidden). Its padding must be at least the focus ring (3px outline
    + 3px offset) so ring edges at the grid edges are not cut, and an equal negative margin keeps options in place."""
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    block = css[css.index("/* Builder */"):css.index("/* Motion */")]
    vp = _decls(block, ".builder__viewport")
    assert vp["overflow"] == "hidden"  # the slide animation is still clipped
    opt = _decls(block, ".builder-option")
    ring = re.search(r"\.builder-option:has\(input:focus-visible\)\s*\{([^}]*)\}", block).group(1)
    width = int(re.search(r"outline:\s*(\d+)px", ring).group(1))
    offset = int(re.search(r"outline-offset:\s*(\d+)px", ring).group(1))
    need = width + offset
    pad = re.fullmatch(r"(\d+)px", vp["padding"])
    mar = re.fullmatch(r"-(\d+)px", vp["margin"])
    assert pad and mar, vp
    assert int(pad.group(1)) >= need and int(mar.group(1)) == int(pad.group(1))
    assert opt["min-height"] == "44px"


def test_backdrop_tier_limit_hooks(site_dirs):
    js = (site_dirs / "assets/js/builder.js").read_text(encoding="utf-8")
    assert "function visibleTiers" in js
    assert "'.builder-option--thumb:not([hidden]) .backdrop-thumb template'" in js
    assert "$$('.backdrop-thumb template')" not in js
    body = js[js.index("function chooseStart"):]
    body = body[:body.index("\n  }\n")]
    assert "P.startState(data, id)" in body
    assert re.search(
        r"\$\$\('\.backdrop-tier'\)\.forEach\(function \(t\) \{\s*"
        r"show\(t, has\(tiers, t\.getAttribute\('data-level'\)\)\);", js)
    pj = (site_dirs / "assets/js/pricing.js").read_text(encoding="utf-8")
    pb = pj[pj.index("function backdropChoices"):]
    pb = pb[:pb.index("\n  }\n")]
    assert "backdrop_level" in pb


# ---- scripts and image ----
def test_scripts_only_on_pricing(site_dirs):
    for out in HTML:
        srcs = [x["src"].split("?")[0] for x in soup(site_dirs, out).find_all("script", src=True)]
        if out == PAGE:
            assert srcs == ["/assets/js/main.js", "/assets/js/pricing.js", "/assets/js/builder.js"]
            tags = soup(site_dirs, out).find_all("script", src=re.compile(r"(pricing|builder)\.js"))
            assert all(t.has_attr("defer") for t in tags)
        else:
            assert srcs == ["/assets/js/main.js"], out


def test_stage_image_and_no_vendor_mentions(site_dirs):
    s = soup(site_dirs, PAGE)
    assert s.select_one('#build img[alt="Salsa 2 photo booth"]')
    assert not s.select("#build figcaption")
    assert (ROOT / "content/vendor/salsa-2/Salsa_2_Booth_A_1.png").is_file()
    for p in site_dirs.rglob("*"):
        if p.is_file() and p.suffix in {".html", ".css", ".js", ".xml", ".txt"}:
            low = p.read_text(encoding="utf-8", errors="ignore").lower()
            assert "photoboothsupply" not in low and "photobooth supply" not in low, p
    for f in (site_dirs / "assets/img").glob("salsa-2-*"):
        assert f.stat().st_size < MAX_IMAGE_FILE_BYTES


def test_vendor_original_unmodified():
    import hashlib
    p = ROOT / "content/vendor/salsa-2/Salsa_2_Booth_A_1.png"
    assert hashlib.sha256(p.read_bytes()).hexdigest() == \
        "c2a2123027bb736a0035a2d9c22a798c5d93221c314c72e968006ff84467b520"


def test_salsa_derivative_is_booth_only(site_dirs):
    """The carry case (x<=477 in the original) must not appear; the crop is the booth's own alpha bbox."""
    src = Image.open(ROOT / "content/vendor/salsa-2/Salsa_2_Booth_A_1.png")
    alpha = src.getchannel("A")
    left, top, right, bottom = config.IMAGES["salsa-2"].crop
    # the crop columns are exactly the booth: transparent gap just left, opaque content on both crop edges
    assert alpha.crop((left - 6, 0, left, src.height)).getbbox() is None
    assert alpha.crop((left, 0, right, src.height)).getbbox() == (0, top, right - left, bottom)
    assert alpha.crop((right, 0, src.width, src.height)).getbbox() is None
    for f in (site_dirs / "assets/img").glob("salsa-2-*.png"):
        with Image.open(f) as im:
            assert im.mode == "RGBA"
            bbox = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
            assert bbox is not None and bbox[0] <= 1 and bbox[2] >= im.width - 1  # booth fills the width
            assert abs(im.width / im.height - (right - left) / (bottom - top)) < 0.01


# ---- metadata and size ----
def test_pricerange_and_budget(site_dirs):
    ld = json.loads(soup(site_dirs, "index.html").find("script", type="application/ld+json").string)
    assert ld["priceRange"] == "$150–$1200"
    js = sum((site_dirs / f"assets/js/{n}").stat().st_size for n in ("pricing.js", "builder.js"))
    assert js <= 28672
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    block = css[css.index("/* Builder */"):css.index("/* Motion */")]
    assert len(block.encode()) <= 12288
    assert "--color-chroma" not in css and "[hidden]" in css


def test_home_teaser(site_dirs):
    t = soup(site_dirs, "index.html").select_one(".pricing-teaser .lead").get_text()
    assert t == "4-hour packages from $400 · 2-hour Instant Book booths from $150 · or build your own"


def _rem(v: str) -> float:
    return float(v.strip().removesuffix("rem"))


def test_stage_image_is_never_upscaled_and_sizes_match(site_dirs):
    """The booth derivative is one 116x576 image: displayed height must stay <= its pixel height / 2 (sharp at
    DPR 2) and `sizes` must describe the displayed width, not a larger one."""
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    block = css[css.index("/* Builder */"):css.index("/* Motion */")]
    mobile = _rem(_decls(block, ".stage__booth")["max-height"])
    desktop = _rem(re.search(r"min-width: 900px\) \{.*?\.stage__booth \{ max-height: ([\d.]+rem)",
                             block, re.S).group(1))
    assert (mobile, desktop) == (12, 18)
    src = config.IMAGES["salsa-2"]
    left, top, right, bottom = src.crop
    w, h = right - left, bottom - top
    for rem in (mobile, desktop):
        assert rem * 16 * 2 <= h
    sizes = soup(site_dirs, PAGE).select_one("#build .stage__frame > picture source")["sizes"]
    wide, narrow = re.search(r"\)\s*(\d+)px,\s*(\d+)px$", sizes).groups()
    assert int(wide) == round(desktop * 16 * w / h) and int(narrow) == round(mobile * 16 * w / h)
    assert int(wide) <= w and int(narrow) <= w


def test_step_bar_layout_rules(site_dirs):
    """4+3 grid from 900px, one row of 7 from 1200px; the labels stay "n. Name"."""
    css = (site_dirs / "assets/css/styles.css").read_text(encoding="utf-8")
    block = css[css.index("/* Builder */"):css.index("/* Motion */")]
    m9 = re.search(r"@media \(min-width: 900px\) \{ \.builder-steps \{([^}]*)\}", block)
    m12 = re.search(r"@media \(min-width: 1200px\) \{ \.builder-steps \{([^}]*)\}", block)
    assert m9 and "grid-template-columns: repeat(4, 1fr)" in m9.group(1)
    assert m12 and "flex-wrap: nowrap" in m12.group(1)
    labels = [b.get_text() for b in soup(site_dirs, PAGE).select(".builder-steps button")]
    assert labels == [f"{i}. {n}" for i, n in enumerate(
        ["Start", "Hours", "Backdrop", "Capture Types", "Guest Photos", "Extras", "Summary"], 1)]


def test_no_unspec_copy_and_no_selection_announcements(site_dirs):
    html = (site_dirs / PAGE).read_text(encoding="utf-8")
    assert "Choose everything yourself" not in html
    js = (site_dirs / "assets/js/builder.js").read_text(encoding="utf-8")
    assert "Selections set" not in js and "Selections reset" not in js
    assert "choose an option at each step" not in js


def test_copy_fallback_is_hidden_on_every_render(site_dirs):
    js = (site_dirs / "assets/js/builder.js").read_text(encoding="utf-8")
    render_summary = js[js.index("function renderSummary"):js.index("function renderNav")]
    assert "copyText.hidden = true" in render_summary


def test_banner_clip_polygons(site_dirs):
    """Each banner layer is clipped to the banner's slanted shape so the floor left of its edge never covers the booth."""
    s = soup(site_dirs, PAGE)
    for b in config.BUILDER["backdrops"]:
        if not b["banner"]:
            assert b["banner_clip"] is None, b["id"]
            continue
        m = re.fullmatch(r"polygon\(([\d.]+)?%? ?100%,([\d.]+)% 0,100% 0,100% 100%\)", b["banner_clip"])
        assert m, b["id"]
        assert 9 < float(m.group(2)) < 15, b["id"]  # 45-degree edge rises about 8.4% of the height
        layer = _inner(s.select_one(f'.stage__photo[data-backdrop="{b["id"]}"]')).select_one(".stage__banner")
        assert f"clip-path:{b['banner_clip']}" in layer["style"].replace("; ", ";"), b["id"]


@pytest.mark.parametrize("mut", [
    lambda d: d["backdrops"][1].pop("banner_clip"),
    lambda d: d["backdrops"][1].update(banner_clip=None),                       # box present, clip missing
    lambda d: d["backdrops"][1].update(banner_clip="url(x)"),
    lambda d: d["backdrops"][1].update(banner_clip="polygon(a b,c d,e f)"),
    lambda d: d["backdrops"][1].update(banner_clip="polygon(0 100%,10% 0)"),            # fewer than 3 points
    lambda d: d["backdrops"][1].update(banner_clip="polygon(0 100%,10% 0,101% 0,100% 100%)"),  # outside 0..100
    lambda d: d["backdrops"][1].update(banner_clip="polygon(0 100%,10% 0,100% 0,100% 100%) x"),
    lambda d: d["backdrops"][1].update(banner_clip="polygon(0 100%,10% 0,100%,100% 100%)"),    # not pairs
    lambda d: d["backdrops"][0].update(banner_clip="polygon(0 0,1% 1%)"),      # own has no photo
])
def test_banner_clip_validation(mut):
    d = copy.deepcopy(config.BUILDER)
    mut(d)
    with pytest.raises(ValueError):
        pricing.validate_builder(d, config.BACKDROP_LEVELS)


# ---- re-check additions (CR3 review fixes) ----
def test_owner_wording_on_every_page_and_in_user_facing_strings(site_dirs):
    """No "overlay" / "photo option" anywhere a visitor can see or hear it: text of all six pages, their
    text-bearing attributes, every label in #builder-data, and the sentences in builder.js and pricing.js."""
    attrs = ("alt", "title", "aria-label", "placeholder", "content", "value")
    for out in HTML:
        s = soup(site_dirs, out)
        seen = [s.get_text(" ")] + [str(e.get(a)) for e in s.find_all(True) for a in attrs if e.get(a)]
        low = " ".join(seen).lower()
        # the `value` attributes of the builder's radios are internal ids ("overlay" is the input *name*, not a value)
        assert "photo option" not in low and "overlay" not in low, out
    labels = [v for n in json.dumps(config.BUILDER).split('"label": ')[1:] for v in [n.split('"')[1]]]
    assert len(labels) > 30 and not [x for x in labels if "overlay" in x.lower() or "photo option" in x.lower()]
    for name in ("builder.js", "pricing.js"):
        js = (site_dirs / "assets/js" / name).read_text(encoding="utf-8")
        sentences = re.findall(r"'((?:[^'\\\n]|\\.)*)'", re.sub(r"/\*.*?\*/", "", js, flags=re.S))  # string literals with a space: visible or spoken copy
        bad = [t for t in sentences if " " in t and re.search(r"overlay|photo option", t, re.I)]
        assert not bad, (name, bad)


def test_builder_step_legends(site_dirs):
    s = soup(site_dirs, PAGE)
    legends = {f["data-step"]: f.find("legend").get_text(" ", strip=True) for f in s.select("#build fieldset.builder-step")}
    assert legends["capture"] == "Capture Types" and legends["guest-photos"] == "Guest Photos"
    assert "Capture Types:" in s.find(id="step-start").get_text(" ")
    assert [e.get_text() for e in s.select("#step-capture .builder-option__name")] == ["Photo", "GIF", "Boomerang", "Video"]


def test_hours_slider_markup_starts_untouched(site_dirs):
    """The no-selection state: slider marked untouched, nothing checked, Next is the only way on and it starts disabled."""
    s = soup(site_dirs, PAGE)
    assert "is-untouched" in s.select_one("#step-hours .hours-slider")["class"]
    assert [li["data-hours"] for li in s.select("#step-hours .hours-slider__ticks li")] == ["2", "3", "4", "5", "6"]
    assert s.select_one("[data-next]").has_attr("disabled") and s.select_one("[data-prev]").has_attr("hidden")
    assert not s.select("#build input[checked], #build option[selected]")


def test_banner_template_wrapper_is_the_only_place_for_backdrop_images(site_dirs):
    """Dropping a <template> wrapper would put 24+ images (or 24 banners) in the live DOM: count them per kind."""
    raw = (site_dirs / PAGE).read_text(encoding="utf-8")
    live = re.sub(r"<template>.*?</template>", "", raw, flags=re.S)
    assert "assets/img/backdrop-" not in live
    inside = re.findall(r"<template>(.*?)</template>", raw, flags=re.S)
    assert len(inside) == 48
    assert sum(t.count('class="stage__banner"') for t in inside) == 18 == raw.count('class="stage__banner"')
