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
        "priceRange": "$150–$1000",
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
