"""Template rendering, <picture> markup, JSON-LD, sitemap and robots."""
import hashlib
import html
import json
import re
from pathlib import Path

from .config import BASE_URL, BUSINESS, HONEYBOOK_URL, OG_IMAGE, PictureUse, Page
from .images import Variant

TOKEN_RE = re.compile(r"\{\{([a-z_]+(?::[a-z0-9_-]+)?)\}\}")


HONEYBOOK_SNIPPET = '''<div class="hb-p-__HB_PLACEMENT_ID__-1"></div><img alt="" height="1" width="1" style="display:none" src="https://www.honeybook.com/p.png?pid=__HB_PLACEMENT_ID__">
<script>
  (function(h,b,s,n,i,p,e,t) {
    h._HB_ = h._HB_ || {};h._HB_.pid = i;;;;
    t=b.createElement(s);t.type="text/javascript";t.async=!0;t.src=n;
    e=b.getElementsByTagName(s)[0];e.parentNode.insertBefore(t,e);
})(window,document,"script","https://widget.honeybook.com/assets_users_production/websiteplacements/placement-controller.min.js","__HB_PLACEMENT_ID__");
</script>
'''.strip()


def honeybook_embed_html(placement_id: str) -> str:
    """Verbatim HoneyBook placement snippet with the id filled in (contact page only)."""
    if not isinstance(placement_id, str) or not re.fullmatch(r"[0-9a-f]{24}", placement_id):
        raise ValueError(f"invalid HoneyBook placement id: {placement_id!r}")
    out = HONEYBOOK_SNIPPET.replace("__HB_PLACEMENT_ID__", placement_id)
    if "__HB_PLACEMENT_ID__" in out or "{{" in out:
        raise ValueError("HoneyBook snippet has unresolved placeholders")
    return out


def render(template: str, ctx: dict[str, str], pictures: dict[str, str]) -> str:
    def repl(m: re.Match) -> str:
        tok = m.group(1)
        if tok.startswith("picture:"):
            return pictures[tok.split(":", 1)[1]]
        return ctx[tok]

    return TOKEN_RE.sub(repl, template)


def _srcset(variants: list[Variant], site_dir: Path) -> str:
    parts = []
    for v in sorted(variants, key=lambda v: v.width):
        rel = "/" + v.path.relative_to(site_dir).as_posix()
        parts.append(f"{rel} {v.width}w")
    return ", ".join(parts)


def picture_html(use: PictureUse, variants: list[Variant], site_dir: Path) -> str:
    fallback_fmt = "png" if any(v.fmt == "png" for v in variants) else "jpg"
    fallback = [v for v in variants if v.fmt == fallback_fmt]
    webp = [v for v in variants if v.fmt == "webp"]
    under = [v for v in fallback if v.width <= 960] or fallback
    main = max(under, key=lambda v: v.width) if any(v.width <= 960 for v in fallback) else min(
        fallback, key=lambda v: v.width)
    src = "/" + main.path.relative_to(site_dir).as_posix()
    loading = ('loading="eager" fetchpriority="high"' if use.eager and use.priority
               else 'loading="eager"' if use.eager else 'loading="lazy"')
    cls = f' class="{html.escape(use.cls, quote=True)}"' if use.cls else ""
    sizes = html.escape(use.sizes, quote=True)
    lines = ["<picture>"]
    if webp:
        lines.append(f'  <source type="image/webp" srcset="{_srcset(webp, site_dir)}" sizes="{sizes}">')
    lines.append(
        f'  <img src="{src}" srcset="{_srcset(fallback, site_dir)}" sizes="{sizes}" '
        f'width="{main.width}" height="{main.height}" alt="{html.escape(use.alt, quote=True)}" '
        f'{loading} decoding="async"{cls}>')
    lines.append("</picture>")
    return "\n".join(lines)


def preload_html(use: PictureUse, variants: list[Variant], site_dir: Path) -> str:
    webp = [v for v in variants if v.fmt == "webp"]
    return ('<link rel="preload" as="image" type="image/webp" '
            f'imagesrcset="{_srcset(webp, site_dir)}" imagesizes="{html.escape(use.sizes, quote=True)}" '
            'fetchpriority="high">')


def jsonld_localbusiness(og_image_url: str) -> str:
    from .config import PAGES
    desc = next(p.description for p in PAGES if p.slug == "index")
    data = {
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": BUSINESS["name"],
        "description": desc,
        "url": BASE_URL + "/",
        "telephone": BUSINESS["phone_e164"],
        "email": BUSINESS["email"],
        "logo": f"{BASE_URL}/assets/img/logo-badge-192.png",
        "image": og_image_url,
        "areaServed": [{"@type": "Place", "name": "Dallas–Fort Worth"},
                       {"@type": "Place", "name": "North Texas"}],
        "priceRange": "$150–$1200",
        "sameAs": [BUSINESS["instagram"], BUSINESS["facebook"]],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def sitemap_xml(pages: list[Page]) -> str:
    urls = "".join(f"  <url><loc>{BASE_URL}{p.path}</loc></url>\n" for p in pages if p.in_sitemap)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n")


def robots_txt() -> str:
    return f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n"


def asset_url(rel_path: str, site_dir: Path) -> str:
    data = (Path(site_dir) / rel_path).read_bytes()
    return f"/{rel_path}?v={hashlib.sha256(data).hexdigest()[:8]}"


# ---------------------------------------------------------------------------
# Pricing page: the builder markup (step 1 holds the package and Instant Book cards)
# ---------------------------------------------------------------------------
def _e(text) -> str:
    return html.escape(str(text), quote=True)


def _items_html(items, indent: str) -> str:
    out = []
    for it in items:
        if isinstance(it, str):
            out.append(f"{indent}<li>{_e(it)}</li>")
        else:
            text, subs = it
            subl = "".join(f"<li>{_e(x)}</li>" for x in subs)
            out.append(f"{indent}<li>{_e(text)}\n{indent}<ul>{subl}</ul>\n{indent}</li>")
    return "\n".join(out)


BOOK_HREF = "/get-in-touch/#book"


def _card_details(inner: str, cid: str) -> str:
    """The collapsible part of a start card. The toggle only appears for JS users below 900px (CSS)."""
    return (f'  <button type="button" class="start-card__toggle" aria-expanded="false" '
            f'aria-controls="start-details-{_e(cid)}">Show what\'s included</button>\n'
            f'  <div class="start-card__details" id="start-details-{_e(cid)}">\n{inner}  </div>\n')


def _card_select(cid: str, title: str) -> tuple[str, str]:
    """Visually hidden radio + the label that wraps the card title (a label cannot hold headings or lists)."""
    radio = (f'  <input class="start-card__input" type="radio" name="start" value="{_e(cid)}" '
             f'id="opt-start-{_e(cid)}" aria-describedby="start-price-{_e(cid)}">\n')
    heading = f'  <h3><label for="opt-start-{_e(cid)}">{_e(title)}</label></h3>\n'
    return radio, heading


def package_cards_html(cards, presets, featured_label: str, pictures: dict) -> str:
    featured_label = featured_label.strip()
    by_id = {p["id"]: p for p in presets}
    out = []
    for c in cards:
        pr = by_id[c["id"]]
        cid = c["id"]
        featured = bool(featured_label) and bool(pr.get("featured"))
        cls = "price-card start-card price-card--featured" if featured else "price-card start-card"
        ribbon = f'\n  <p class="price-card__ribbon">{_e(featured_label)}</p>' if featured else ""
        radio, heading = _card_select(cid, c["title"])
        inner = (f'    <p class="price-card__intro">This package includes:</p>\n'
                 f'    <ul class="feature-list">\n{_items_html(c["items"], "      ")}\n    </ul>\n')
        out.append(
            f'<article class="{cls}" data-package="{_e(cid)}" id="package-{_e(cid)}">{ribbon}\n'
            + radio
            + f'  {pictures["tier-" + cid]}\n' + heading
            + f'  <p class="price" id="start-price-{_e(cid)}">${pr["price"]}</p>\n'
            f'  <p class="price-card__term">{_e(c["term"])}</p>\n'
            '  <p class="start-card__selected" aria-hidden="true">Selected</p>\n'
            + _card_details(inner, cid)
            + f'  <a class="btn btn--secondary start-card__cta" href="{BOOK_HREF}">Free Consultation</a>\n'
            "</article>")
    return "\n".join(out)


def instant_cards_html(cards, instant) -> str:
    by_id = {i["id"]: i for i in instant}
    out = []
    for c in cards:
        cid = c["id"]
        lead = f'  <p>{_e(c["lead"])}</p>\n' if c.get("lead") else ""
        groups = ""
        for g in c["groups"]:
            if g.get("intro"):
                groups += f'    <p class="price-card__intro">{_e(g["intro"])}</p>\n'
            groups += f'    <ul class="feature-list">\n{_items_html(g["items"], "      ")}\n    </ul>\n'
        radio, heading = _card_select(cid, c["title"])
        out.append(
            f'<article class="price-card start-card" data-package="{_e(cid)}" id="package-{_e(cid)}">\n'
            + radio + heading
            + f'  <p class="price" id="start-price-{_e(cid)}">${by_id[cid]["price"]}</p>\n{lead}'
            '  <p class="start-card__selected" aria-hidden="true">Selected</p>\n'
            + _card_details(groups, cid)
            + f'  <a class="btn btn--primary start-card__cta" href="{BOOK_HREF}">Book Now</a>\n'
            "</article>")
    return "\n".join(out)


def _plus(n: int) -> str:
    return "Free" if n == 0 else f"+${n}"


STEPS = [("start", "Start", "Choose a starting point"), ("hours", "Hours", "Rental length"),
         ("backdrop", "Backdrop", "Backdrop"), ("capture", "Capture Types", "Capture Types"),
         ("guest-photos", "Guest Photos", "Guest Photos"), ("extras", "Extras", "Gallery & extras"),
         ("summary", "Summary", "Summary")]


def builder_html(data: dict, featured_label: str, pictures: dict, package_cards: list,
                 instant_cards: list) -> str:
    h = data["hours"]
    n_steps = len(STEPS)

    def option(kind, group, value, name, price_text, *, extra_cls="", lead="", tail="", attrs=""):
        iid = f"opt-{group}-{value}"
        return (f'<label class="builder-option{extra_cls}" data-option="{_e(group)}:{_e(value)}">'
                f'<input type="{kind}" name="{group}" value="{_e(value)}" id="{iid}"{attrs}>{lead}'
                f'<span class="builder-option__body"><span class="builder-option__name">{_e(name)}</span>'
                f'<span class="builder-option__price" data-price>{_e(price_text)}</span>{tail}</span></label>')

    steps = {}
    custom = ('<label class="builder-option builder-option--start" data-option="start:custom">'
              '<input type="radio" name="start" value="custom" id="opt-start-custom">'
              '<span class="builder-option__body"><span class="builder-option__name">Build your own</span>'
              '<span class="builder-option__price">\u00C0 la carte</span></span></label>')
    steps["start"] = "\n".join([
        '<p class="builder-note">Every booth includes photos delivered by email or text.</p>',
        f'<div class="builder-options start-custom js-only">{custom}</div>',
        '<p class="builder-group">Packages</p>',
        '<div class="pricing-grid start-cards">',
        package_cards_html(package_cards, data["presets"], featured_label, pictures),
        '</div>',
        '<p class="builder-group">Instant Book booths</p>',
        '<div class="instant-grid start-cards">',
        instant_cards_html(instant_cards, data["instant"]),
        '</div>'])

    ticks = "".join(f'<li data-hours="{n}">{n}h</li>' for n in range(h["min"], h["max"] + 1))
    steps["hours"] = (
        '<div class="hours-slider is-untouched">\n'
        f'  <p class="hours-slider__value" aria-hidden="true"><span data-hours-text>{h["min"]} hours</span> '
        '<span class="builder-option__price" data-hours-price></span></p>\n'
        f'  <input type="range" class="hours-slider__input" id="opt-hours" name="hours" min="{h["min"]}" '
        f'max="{h["max"]}" step="1" value="{h["min"]}" aria-labelledby="step-hours-legend" '
        f'aria-valuetext="{h["min"]} hours">\n'
        f'  <ol class="hours-slider__ticks" aria-hidden="true">{ticks}</ol>\n'
        '</div>')

    own = next(b for b in data["backdrops"] if b["level"] is None)
    own_opt = option("radio", "backdrop", own["id"], own["label"], _plus(own["price"]),
                     lead='<span class="swatch" data-swatch="own" aria-hidden="true"></span>')
    tiers = []
    for lv in data["levels"]:
        thumbs = "".join(
            f'<label class="builder-option builder-option--thumb" data-option="backdrop:{_e(b["id"])}">'
            f'<input type="radio" name="backdrop" value="{_e(b["id"])}" id="opt-backdrop-{_e(b["id"])}">'
            f'<span class="backdrop-thumb"><template>{pictures["backdrop-thumb-" + b["id"]]}</template></span>'
            f'<span class="builder-option__body"><span class="builder-option__name">{_e(b["label"])}</span>'
            f'<span class="builder-option__price" data-price>{_e(_plus(b["price"]))}</span></span></label>\n'
            for b in data["backdrops"] if b["level"] == lv)
        tiers.append(
            f'<div class="backdrop-tier" data-level="{_e(lv)}" role="group" aria-labelledby="backdrop-tier-{_e(lv)}">\n'
            f'<p class="builder-group backdrop-tier__title" id="backdrop-tier-{_e(lv)}">{_e(lv.capitalize())} '
            '<span class="backdrop-tier__note" data-tier-note hidden></span></p>\n'
            f'<div class="backdrop-grid">\n{thumbs}</div>\n</div>')
    steps["backdrop"] = f'<div class="builder-options backdrop-own">{own_opt}</div>\n' + "\n".join(tiers)

    ph = data["photo"]
    steps["capture"] = (
        '<p id="builder-photo-hint" class="builder-hint">Choose at least %d. %d\u2013%d capture types are free; '
        '%d or %d add $%d.</p>'
        % (ph["min"], ph["min"], ph["free_up_to"], ph["free_up_to"] + 1, len(ph["choices"]), ph["surcharge"])
        + '<div class="builder-options" role="group" aria-describedby="builder-photo-hint">'
        + "".join(option("checkbox", "photo", c["id"], c["label"], "") for c in ph["choices"])
        + "</div>")

    steps["guest-photos"] = '<div class="builder-options">' + "".join(
        option("radio", "overlay", o["id"], o["label"], _plus(o["price"])) for o in data["overlays"]) + "</div>"

    def extra_opt(e):
        tail = f'<span class="builder-option__note">{_e(e["note"])}</span>' if e.get("note") else ""
        return option("checkbox", "extras", e["id"], e["label"], _plus(e["price"]), tail=tail)

    steps["extras"] = (
        '<div class="builder-options builder-options--extras">'
        + option("checkbox", "filters", "on", data["filters"]["label"], _plus(data["filters"]["price"]),
                 extra_cls=" builder-option--switch", attrs=' role="switch"')
        + "".join(extra_opt(e) for e in data["extras"])
        + "</div>\n"
        '<p class="builder-included">Receive photos by email or text: included with every booth</p>')

    steps["summary"] = (
        '<ul class="builder-summary" id="builder-summary"></ul>\n'
        '<p class="builder-summary__note" id="builder-summary-note" hidden></p>\n'
        '<div class="builder-summary__actions">\n'
        '  <button type="button" class="btn btn--secondary" data-copy>Copy my build</button>\n'
        '  <a class="btn btn--primary" href="/get-in-touch/#book">Book Now</a>\n</div>\n'
        '<p class="builder-summary__hint">Copy your build so you can share it with us when you book.</p>\n'
        '<p role="status" id="builder-copy-status" class="builder-summary__status"></p>\n'
        '<textarea readonly id="builder-copy-text" class="builder-summary__text" rows="8" '
        'aria-label="Your build as text" hidden></textarea>')

    current = ' aria-current="step"'
    nav = "".join(
        f'<li><button type="button" data-goto="{i}"{current if i == 0 else ""}'
        f'{" disabled" if i else ""}>{i + 1}. {_e(label)}</button></li>'
        for i, (sid, label, _) in enumerate(STEPS))
    fields = "".join(
        f'<fieldset class="builder-step" id="step-{sid}" data-step="{sid}"{"" if i == 0 else " hidden"}>'
        f'<legend class="builder-step__legend{" js-only" if i == 0 else ""}" id="step-{sid}-legend" tabindex="-1">'
        f'{_e(legend)}</legend>\n{steps[sid]}\n</fieldset>\n'
        for i, (sid, _, legend) in enumerate(STEPS))
    def banner(b):
        """Printed name banner cut from the same photo, drawn above the booth (CSS z-index)."""
        if not b.get("banner"):
            return ""
        x0, y0, x1, y1 = b["banner"]
        pos = (f"left:{x0:g}%;top:{y0:g}%;width:{x1 - x0:.1f}%;height:{y1 - y0:.1f}%"
               f"{';clip-path:' + b['banner_clip'] if b.get('banner_clip') else ''}")
        return (f'<div class="stage__banner" style="{pos}" aria-hidden="true">'
                f'{pictures["backdrop-banner-" + b["id"]]}</div>')

    photos = "".join(
        f'    <div class="stage__photo" data-backdrop="{_e(b["id"])}" hidden>'
        f'<template><div class="stage__art">{pictures["backdrop-stage-" + b["id"]]}{banner(b)}</div></template></div>\n'
        for b in data["backdrops"] if b["level"] is not None)
    return (
        '<div class="builder">\n'
        '<div class="builder__stage js-only">\n'
        '  <div class="stage">\n'
        '    <div class="stage__frame">\n'
        '    <div class="stage__backdrop" data-swatch="none" aria-hidden="true"></div>\n'
        + photos +
        f'    {pictures["builder-stage"]}\n'
        '    </div>\n'
        '    <p class="stage__caption" hidden></p>\n'
        '  </div>\n'
        '  <div class="builder__total">\n'
        '    <p class="builder__amount">\u2014</p>\n'
        '    <p class="builder__mode" tabindex="-1"></p>\n'
        '    <button type="button" class="btn btn--secondary" data-reset hidden></button>\n'
        '    <p class="builder__savings" hidden></p>\n'
        '    <p class="visually-hidden" id="builder-live" aria-live="polite" aria-atomic="true"></p>\n'
        '  </div>\n'
        '</div>\n'
        '<div class="builder__panel">\n'
        f'  <nav class="js-only" aria-label="Builder steps"><ol class="builder-steps">{nav}</ol></nav>\n'
        f'  <p class="builder__progress js-only">Step 1 of {n_steps}</p>\n'
        '  <form class="builder__form" novalidate>\n'
        '    <div class="builder__viewport">\n' + fields +
        '    </div>\n'
        '    <div class="builder__nav js-only">\n'
        '      <button type="button" class="btn btn--secondary" data-prev hidden>Back</button>\n'
        '      <button type="button" class="btn btn--primary" data-next aria-describedby="builder-need" disabled>Next</button>\n'
        '      <p class="builder__need" id="builder-need">Choose a starting point to continue.</p>\n'
        '    </div>\n'
        '  </form>\n'
        '</div>\n'
        '</div>')
