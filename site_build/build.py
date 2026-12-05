"""Build orchestration: images, assets, pages, sitemap, robots."""
import datetime
import html
import json
import logging
import re
import shutil
from pathlib import Path

from . import config as C
from .images import make_banner_derivatives, make_derivatives, make_favicons
from .pricing import builder_json, validate_backdrop_photos, validate_builder
from .render import (asset_url, builder_html, honeybook_embed_html, jsonld_localbusiness, picture_html,
                     preload_html, render, robots_txt, sitemap_xml)

log = logging.getLogger(__name__)
PKG = Path(__file__).resolve().parent
NAV = [("pricing", "nav_pricing"), ("services", "nav_services"),
       ("about", "nav_about"), ("contact", "nav_contact")]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


_DERIVATIVE_NAME = re.compile(r".+-\d+\.(?:jpg|webp|png)")


def _img_bytes(out: Path) -> tuple[int, int]:
    files = [p for p in (out / "assets" / "img").rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def _make_images(out: Path, content: Path, force: bool) -> dict:
    variants = {}
    for key, src in C.IMAGES.items():
        if src.box:
            variants[key] = make_banner_derivatives(content / src.dir / src.file, out / "assets" / "img", key,
                                                    src.widths, src.formats, src.box, force=force)
        else:
            variants[key] = make_derivatives(content / src.dir / src.file, out / "assets" / "img", key,
                                             src.widths, src.formats, crop=src.crop, force=force)
    keep = {v.path for vs in variants.values() for v in vs}
    keep.update(make_favicons(content / "media" / C.IMAGES["logo-badge"].file, out, force=force))
    # Orphans from removed or renamed images, or a changed crop. Only flat generated derivatives
    # (`<name>-<width>.jpg|webp|png`) directly in assets/img: hand-placed files, subfolders and symlinks stay.
    for p in (out / "assets" / "img").iterdir():
        if p.is_file() and not p.is_symlink() and p not in keep and _DERIVATIVE_NAME.fullmatch(p.name):
            p.unlink()
    return variants


def build(out: Path = C.SITE_DIR, content: Path = C.CONTENT_DIR, *, force: bool = False) -> dict:
    out, content = Path(out), Path(content)
    validate_builder(C.BUILDER, C.BACKDROP_LEVELS)
    validate_backdrop_photos(C.BACKDROP_PHOTOS, C.BANNER_BOXES, C.BANNER_CLIPS, C.NO_BANNER_IDS)
    variants = _make_images(out, content, force)
    n, size = _img_bytes(out)
    if size > C.IMAGE_BUDGET_BYTES:
        raise RuntimeError(f"image weight {size} bytes exceeds budget {C.IMAGE_BUDGET_BYTES}")
    bsize = sum(p.stat().st_size for p in (out / "assets" / "img").glob("backdrop-*") if p.is_file())
    if bsize > C.BACKDROP_IMAGE_BUDGET_BYTES:
        raise RuntimeError(f"backdrop image weight {bsize} bytes exceeds budget {C.BACKDROP_IMAGE_BUDGET_BYTES}")

    for rel in ("css/styles.css", "js/main.js", "js/pricing.js", "js/builder.js"):
        dst = out / "assets" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PKG / "static" / rel, dst)

    pictures = {k: picture_html(u, variants[u.image], out) for k, u in C.PICTURES.items()}

    featured = C.FEATURED_LABEL.strip()
    pricing_ctx = {
        "builder": builder_html(C.BUILDER, featured, pictures, C.PACKAGE_CARDS, C.INSTANT_CARDS),
        "builder_data": ('<script type="application/json" id="builder-data">'
                         + builder_json(C.BUILDER) + "</script>"),
        "page_scripts": (f'<script src="{asset_url("assets/js/pricing.js", out)}" defer></script>\n'
                         f'<script src="{asset_url("assets/js/builder.js", out)}" defer></script>'),
    }
    empty_pricing_ctx = {k: "" for k in pricing_ctx}
    b = C.BUSINESS
    base_tpl = (PKG / "templates" / "base.html").read_text(encoding="utf-8")
    og_url = f"{C.BASE_URL}/assets/img/{C.OG_IMAGE}"
    year = str(datetime.date.today().year)
    written = []
    for page in C.PAGES:
        head_extra = []
        if page.preload:
            head_extra.append(preload_html(C.PICTURES[page.preload],
                                           variants[C.PICTURES[page.preload].image], out))
        if page.jsonld:
            head_extra.append('<script type="application/ld+json">\n'
                              + jsonld_localbusiness(og_url).replace("</", "<\\/") + "\n</script>")
        is_404 = page.out == "404.html"
        ctx = {
            "canonical_link": "" if is_404 else f'<link rel="canonical" href="{C.BASE_URL}{page.path}">',
            "og_url_meta": ('<meta name="robots" content="noindex">' if is_404
                            else f'<meta property="og:url" content="{C.BASE_URL}{page.path}">'),
            "title": html.escape(page.title), "description": html.escape(page.description, quote=True),
            "canonical": f"{C.BASE_URL}{page.path}", "og_image": og_url,
            "og_image_alt": html.escape(C.PICTURES["home-hero"].alt, quote=True),
            "page_class": f"page-{page.slug}", "head_extra": "\n".join(head_extra),
            "year": year, "css_url": asset_url("assets/css/styles.css", out),
            "js_url": asset_url("assets/js/main.js", out),
            "phone_display": b["phone_display"], "phone_href": b["phone_href"], "email": b["email"],
            "instagram": b["instagram"], "facebook": b["facebook"], "honeybook_url": C.HONEYBOOK_URL,
            "featured_label": html.escape(featured),
            "honeybook_embed": (honeybook_embed_html(C.HONEYBOOK_PLACEMENT_ID)
                                if page.slug == "get-in-touch" else ""),
        }
        ctx.update(pricing_ctx if page.slug == "pricing" else empty_pricing_ctx)
        for key, tok in NAV:
            ctx[tok] = ' aria-current="page"' if page.nav_key == key else ""
        body = render((PKG / "templates" / f"{page.slug}.html").read_text(encoding="utf-8"), ctx, pictures)
        ctx["content"] = body
        doc = render(base_tpl, ctx, pictures)
        head, sep, rest = doc.partition("</head>")  # empty tokens (head_extra, page_scripts) leave blank lines
        doc = re.sub(r"\n{2,}", "\n", head) + sep + rest
        _write(out / page.out, doc)
        written.append(out / page.out)

    _write(out / "sitemap.xml", sitemap_xml(C.PAGES))
    _write(out / "robots.txt", robots_txt())
    n, size = _img_bytes(out)
    return {"pages": written, "images": n, "image_bytes": size}
