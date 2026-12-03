"""Pure HTML parsing: page HTML + URL in, plain dicts out."""
import json
import re
from urllib.parse import unquote, urljoin, urlsplit

from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

from .config import SOCIAL_HOST_SUFFIXES, VIDEO_HOST_SUFFIXES
from .urls import host_matches, is_site_host, normalize_url

REMOVE_TAGS = ("script", "style", "noscript", "template", "svg")
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
SPACED_TAGS = set(HEADINGS) | {
    "p", "div", "section", "article", "li", "ul", "ol", "blockquote", "table", "tr",
    "td", "th", "br", "header", "footer", "main", "nav", "aside", "figure", "form",
}
BLOCKISH = set(HEADINGS) | {
    "p", "ul", "ol", "li", "blockquote", "table", "img", "iframe", "video", "div",
    "section", "article", "form", "button", "pre",
}
PHONE_RE = re.compile(r"\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")


# ---------------------------------------------------------------- helpers
def _collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _text(el, exclude=()) -> str:
    parts: list[str] = []

    def rec(node):
        for child in node.children:
            if isinstance(child, Tag):
                if child.name in exclude:
                    continue
                spaced = child.name in SPACED_TAGS
                if spaced:
                    parts.append(" ")
                rec(child)
                if spaced:
                    parts.append(" ")
            elif type(child) is NavigableString:
                parts.append(str(child))

    rec(el)
    return _collapse("".join(parts))


def _classes(tag) -> str:
    cls = tag.get("class") or []
    if isinstance(cls, str):
        cls = [cls]
    return " ".join(cls).lower()


def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""


def _is_video_host_url(url: str) -> bool:
    return host_matches(_host(url), VIDEO_HOST_SUFFIXES)


# ---------------------------------------------------------------- srcset
def parse_srcset(srcset: str, base: str) -> list[tuple[str, float, str]]:
    srcset = (srcset or "").strip()
    if not srcset:
        return []
    candidates = re.split(r",\s+", srcset)
    if candidates:
        candidates[-1] = candidates[-1].rstrip().rstrip(",")
    out = []
    for cand in candidates:
        bits = cand.split()
        if not bits:
            continue
        url = bits[0]
        if not url or url.lower().startswith("data:"):
            continue
        value, unit = 1.0, "x"
        if len(bits) > 1:
            desc = bits[1].lower()
            if desc[-1:] in ("w", "x"):
                try:
                    value, unit = float(desc[:-1]), desc[-1]
                except ValueError:
                    pass
        out.append((urljoin(base, url), value, unit))
    return out


def pick_largest_srcset(srcset: str, base: str) -> str | None:
    cands = parse_srcset(srcset, base)
    if not cands:
        return None
    if any(c[2] == "w" for c in cands):
        cands = [c for c in cands if c[2] == "w"]
    best = None
    for c in cands:
        if best is None or c[1] >= best[1]:
            best = c
    return best[0]


# ---------------------------------------------------------------- links
def extract_links(html: str, page_url: str) -> list[dict]:
    return _links(BeautifulSoup(html, "html.parser"), page_url)


def _links(soup, page_url: str) -> list[dict]:
    out, seen = [], set()
    for a in soup.find_all("a", href=True):
        url = normalize_url(a["href"], page_url)
        if url is None or url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "text": _text(a), "internal": is_site_host(_host(url))})
    return out


_STYLE_URL_RE = re.compile(r"url\(\s*(?:\"([^\"]*)\"|'([^']*)'|([^)\s'\"]*))\s*\)", re.I)


def extract_style_urls(style: str, base: str) -> list[str]:
    out = []
    for m in _STYLE_URL_RE.finditer(style or ""):
        raw = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        if raw and not raw.lower().startswith("data:"):
            out.append(urljoin(base, raw))
    return out


# ---------------------------------------------------------------- images
def _img_candidate(tag, base: str) -> tuple[str, str] | None:
    """Return (raw absolute url, source) for an <img>, or None."""
    for attr in ("srcset", "data-srcset"):
        if tag.get(attr):
            url = pick_largest_srcset(tag[attr], base)
            if url:
                return url, "srcset"
    for attr in ("data-src", "data-image", "src"):
        val = (tag.get(attr) or "").strip()
        if val and not val.lower().startswith("data:"):
            return urljoin(base, val), "img"
    return None


def _collect_images(soup, base: str) -> list[dict]:
    out, seen = [], set()

    def add(raw, alt, source):
        if not raw or raw.lower().startswith("data:"):
            return
        url = normalize_url(raw, base)
        if url is None or url in seen:
            return
        seen.add(url)
        out.append({"url": url, "alt": alt, "source": source})

    for tag in soup.find_all(True):
        name = tag.name
        if name == "img":
            if str(tag.get("width", "")).strip() == "1" and str(tag.get("height", "")).strip() == "1":
                pass
            else:
                cand = _img_candidate(tag, base)
                if cand:
                    hint = " ".join([tag.get("src") or "", tag.get("data-src") or "",
                                     tag.get("alt") or "", _classes(tag), str(tag.get("id") or "")]).lower()
                    source = "logo" if "logo" in hint else cand[1]
                    add(cand[0], _collapse(tag.get("alt") or ""), source)
        elif name == "source" and tag.parent is not None and tag.parent.name == "picture":
            srcset = tag.get("srcset") or tag.get("data-srcset")
            if srcset:
                add(pick_largest_srcset(srcset, base), "", "picture")
        elif name == "meta":
            key = (tag.get("property") or tag.get("name") or "").lower()
            if key in ("og:image", "twitter:image"):
                add(urljoin(base, (tag.get("content") or "").strip()) if tag.get("content") else None, "", "og")
        elif name == "link":
            rel = tag.get("rel") or []
            if isinstance(rel, str):
                rel = rel.split()
            if any(r.lower() in ("icon", "apple-touch-icon", "apple-touch-icon-precomposed") for r in rel):
                if tag.get("href"):
                    add(urljoin(base, tag["href"].strip()), "", "icon")
        if tag.get("style"):
            for u in extract_style_urls(tag["style"], base):
                add(u, "", "style")
        for attr in ("data-bg", "data-background-image"):
            if tag.get(attr):
                val = tag[attr].strip()
                urls = extract_style_urls(val, base) if "url(" in val.lower() else [urljoin(base, val)]
                for u in urls:
                    add(u, "", "style")
    return out


# ---------------------------------------------------------------- JSON-LD
def _json_ld(soup) -> list:
    items = []
    for script in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or script.get_text() or "")
        except (ValueError, TypeError):
            continue
        for top in (data if isinstance(data, list) else [data]):
            if isinstance(top, dict) and isinstance(top.get("@graph"), list):
                items.extend(top["@graph"])
            else:
                items.append(top)
    return items


# ---------------------------------------------------------------- videos / iframes / forms
def _collect_media_refs(soup, base: str):
    videos, iframes, seen = [], [], set()

    def add_video(raw, kind):
        url = normalize_url(raw, base) if raw else None
        if url and url not in seen:
            seen.add(url)
            videos.append({"url": url, "kind": kind})

    for tag in soup.find_all(["iframe", "video", "source", "embed", "a"]):
        if tag.name == "iframe":
            src = (tag.get("src") or tag.get("data-src") or "").strip()
            url = normalize_url(src, base) if src else None
            if not url:
                continue
            if _is_video_host_url(url):
                add_video(url, "iframe")
            else:
                iframes.append({"url": url, "title": _collapse(tag.get("title") or "")})
        elif tag.name == "video":
            add_video(tag.get("src"), "video")
        elif tag.name == "source":
            if tag.parent is not None and tag.parent.name == "video":
                add_video(tag.get("src"), "source")
        elif tag.name == "embed":
            add_video(tag.get("src"), "embed")
        elif tag.name == "a" and tag.get("href"):
            url = normalize_url(tag["href"], base)
            if url and _is_video_host_url(url):
                add_video(url, "link")
    return videos, iframes


def _collect_forms(soup, base: str) -> list[dict]:
    forms = []
    for form in soup.find_all("form"):
        action = normalize_url(form.get("action") or "", base) if form.get("action") else None
        fields = []
        for el in form.find_all(["input", "select", "textarea"]):
            ftype = (el.get("type") or "text").lower() if el.name == "input" else el.name
            if el.name == "input" and ftype in ("hidden", "submit"):
                continue
            label = ""
            if el.get("id"):
                lab = soup.find("label", attrs={"for": el["id"]})
                if lab:
                    label = _text(lab)
            if not label:
                wrap = el.find_parent("label")
                if wrap:
                    label = _text(wrap)
            if not label:
                label = _collapse(el.get("placeholder") or el.get("aria-label") or "")
            fields.append({"name": el.get("name"), "type": ftype, "label": label})
        forms.append({"action": action or base,
                      "method": (form.get("method") or "get").strip().lower() or "get",
                      "fields": fields})
    return forms


# ---------------------------------------------------------------- blocks
def _clean(soup):
    for tag in soup.find_all(REMOVE_TAGS):
        if not tag.decomposed:
            tag.decompose()
    for tag in soup.find_all(True):
        if tag.decomposed:
            continue
        if tag.has_attr("hidden") or str(tag.get("aria-hidden", "")).lower() == "true":
            tag.decompose()


def _is_button(tag) -> bool:
    if tag.name not in ("a", "button"):
        return False
    cls = _classes(tag)
    return "btn" in cls or "button" in cls or (tag.get("role") or "").lower() == "button"


def _has_block_desc(tag) -> bool:
    for d in tag.find_all(True):
        if d.name in BLOCKISH or _is_button(d):
            return True
    return False


def _list_items(lst, depth=1) -> list[str]:
    items = []
    for li in lst.find_all("li", recursive=False):
        text = _text(li, exclude=("ul", "ol"))
        if text:
            items.append("- " * (depth - 1) + text)
        for sub in li.find_all(["ul", "ol"]):
            if sub.find_parent(["ul", "ol"]) is lst:
                items.extend(_list_items(sub, depth + 1))
    return items


def _emit(tag, base: str, out: list) -> bool:
    name = tag.name
    if name in ("label", "select", "textarea", "input", "option"):
        return True  # form controls are captured under "forms", not as text blocks
    if name in HEADINGS:
        text = _text(tag)
        if text:
            out.append({"type": "heading", "level": int(name[1]), "text": text})
        return True
    if name == "p":
        text = _text(tag)
        if text:
            out.append({"type": "paragraph", "text": text})
        return True
    if name in ("ul", "ol"):
        items = _list_items(tag)
        if items:
            out.append({"type": "list", "ordered": name == "ol", "items": items})
        return True
    if name == "blockquote":
        text = _text(tag)
        if text:
            out.append({"type": "blockquote", "text": text})
        return True
    if name == "img":
        cand = _img_candidate(tag, base)
        url = normalize_url(cand[0], base) if cand else None
        if url:
            out.append({"type": "image", "url": url, "alt": _collapse(tag.get("alt") or "")})
        return True
    if name == "iframe":
        src = (tag.get("src") or tag.get("data-src") or "").strip()
        url = normalize_url(src, base) if src else None
        if url and _is_video_host_url(url):
            out.append({"type": "video", "url": url})
        return True
    if name == "video":
        src = tag.get("src")
        if not src:
            s = tag.find("source", src=True)
            src = s["src"] if s else None
        url = normalize_url(src, base) if src else None
        if url:
            out.append({"type": "video", "url": url})
        return True
    if name == "table":
        rows = []
        for tr in tag.find_all("tr"):
            cells = [_text(c) for c in tr.find_all(["th", "td"])]
            if any(cells):
                rows.append(cells)
        if rows:
            out.append({"type": "table", "rows": rows})
        return True
    if _is_button(tag):
        text = _text(tag) or _collapse(tag.get("aria-label") or "")
        if text:
            url = normalize_url(tag["href"], base) if name == "a" and tag.get("href") else None
            out.append({"type": "button", "text": text, "url": url})
        return True
    if name in ("div", "section", "span") and not _has_block_desc(tag):
        text = _text(tag)
        if text:
            out.append({"type": "paragraph", "text": text})
        return True
    return False


def _walk(el, base: str, out: list) -> None:
    for child in list(el.children):
        if isinstance(child, Tag):
            if not _emit(child, base, out):
                _walk(child, base, out)
        elif type(child) is NavigableString:
            text = _collapse(str(child))
            if text:
                out.append({"type": "paragraph", "text": text})


def _blocks(soup, base: str) -> list[dict]:
    root = soup.find("main") or soup.find(attrs={"role": "main"})
    if root is None:
        root = soup.body or soup
        for t in root.find_all(["header", "nav", "footer"]):
            if not t.decomposed:
                t.decompose()
    raw: list[dict] = []
    _walk(root, base, raw)
    blocks = []
    for b in raw:
        if blocks and blocks[-1] == b:
            continue
        blocks.append(b)
    return blocks


# ---------------------------------------------------------------- page
def extract_page(html: str, page_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    json_ld = _json_ld(soup)
    images = _collect_images(soup, page_url)
    videos, iframes = _collect_media_refs(soup, page_url)
    forms = _collect_forms(soup, page_url)
    links = _links(soup, page_url)

    title = _collapse(soup.title.get_text()) if soup.title else ""

    def meta(attr, key):
        tag = soup.find("meta", attrs={attr: key})
        val = _collapse(tag.get("content") or "") if tag else ""
        return val or None

    canonical = None
    for link in soup.find_all("link", href=True):
        rel = link.get("rel") or []
        if "canonical" in ([rel] if isinstance(rel, str) else [r.lower() for r in rel]):
            canonical = normalize_url(link["href"], page_url)
            break
    html_tag = soup.find("html")
    lang = (html_tag.get("lang") or "").strip() if html_tag else ""

    _clean(soup)
    headings = [{"level": int(h.name[1]), "text": t}
                for h in soup.find_all(HEADINGS) if (t := _text(h))]
    blocks = _blocks(soup, page_url)

    return {
        "url": page_url,
        "title": title or None,
        "meta_description": meta("name", "description"),
        "og": {k: meta("property", "og:" + k) for k in ("title", "description", "image", "type", "site_name")},
        "canonical": canonical,
        "lang": lang or None,
        "headings": headings,
        "blocks": blocks,
        "links": links,
        "images": images,
        "videos": videos,
        "iframes": iframes,
        "forms": forms,
        "json_ld": json_ld,
    }


# ---------------------------------------------------------------- site info
def _header_footer_text(soup) -> str:
    els = soup.find_all(["header", "footer"]) + soup.find_all(attrs={"role": "contentinfo"})
    return " ".join(_text(e) for e in els)


def _digits(s: str) -> str:
    d = re.sub(r"\D", "", s)
    return d[1:] if len(d) == 11 and d.startswith("1") else d


def extract_site_info(html: str, page_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    json_ld = _json_ld(soup)
    images = _collect_images(soup, page_url)
    hf_text = _header_footer_text(soup)

    # business name
    name = None
    for item in json_ld:
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            continue
        types = item.get("@type") or []
        types = [types] if isinstance(types, str) else [t for t in types if isinstance(t, str)]
        if any(t in ("Organization", "LocalBusiness") or t.endswith("Business") for t in types):
            if item["name"].strip():
                name = item["name"].strip()
                break
    if not name:
        tag = soup.find("meta", attrs={"property": "og:site_name"})
        name = _collapse(tag.get("content") or "") if tag else ""
    if not name:
        header = soup.find("header")
        if header:
            imgs = [i for i in header.find_all("img") if _collapse(i.get("alt") or "")]
            logo_imgs = [i for i in imgs if "logo" in (" ".join([i.get("src") or "", _classes(i),
                                                                str(i.get("id") or "")]).lower())]
            pick = (logo_imgs or imgs or [None])[0]
            name = _collapse(pick.get("alt")) if pick else ""
    if not name and soup.title:
        t = _collapse(soup.title.get_text())
        idx = max(t.rfind(" | "), t.rfind(" - "))
        if idx >= 0:
            name = t[idx + 3:].strip()

    # phones / emails
    phones, seen_digits = [], set()

    def add_phone(p):
        p = p.strip()
        key = _digits(p)
        if key and key not in seen_digits:
            seen_digits.add(key)
            phones.append(p)

    emails, seen_email = [], set()

    def add_email(e):
        e = e.strip().rstrip(".").lower()
        if e and e not in seen_email:
            seen_email.add(e)
            emails.append(e)

    social: dict[str, str] = {}
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        low = href.lower()
        if low.startswith("tel:"):
            add_phone(unquote(href[4:]))
        elif low.startswith("mailto:"):
            add_email(unquote(href[7:].split("?", 1)[0]))
        else:
            url = normalize_url(href, page_url)
            if not url:
                continue
            parts = urlsplit(url)
            if any(s in parts.path for s in ("/sharer", "/intent/", "/share")):
                continue
            host = parts.hostname or ""
            label = None
            for suffix, nm in SOCIAL_HOST_SUFFIXES.items():
                if host_matches(host, (suffix,)):
                    label = nm
                    break
            if label is None and host_matches(host, ("google.com",)) and parts.path.startswith("/maps"):
                label = "google"
            if label and label not in social:
                social[label] = url
    for m in PHONE_RE.finditer(hf_text):
        add_phone(m.group(0))
    for m in EMAIL_RE.finditer(hf_text):
        add_email(m.group(0))

    address = None
    for item in json_ld:
        if isinstance(item, dict) and item.get("address"):
            address = item["address"]
            break

    logo = next((i["url"] for i in images if i["source"] == "logo"), None)
    footer = soup.find("footer") or soup.find(attrs={"role": "contentinfo"})
    return {
        "business_name": name or None,
        "phones": phones,
        "emails": emails,
        "social": social,
        "address": address,
        "logo": logo,
        "footer_text": (_text(footer) or None) if footer else None,
    }


# ---------------------------------------------------------------- nav
def _nav_from_ul(ul, base: str) -> list[dict]:
    items = []
    for li in ul.find_all("li", recursive=False):
        nested = [u for u in li.find_all("ul") if u.find_parent("li") is li]
        a = None
        for cand in li.find_all("a"):
            if not any(cand in u.descendants for u in nested):
                a = cand
                break
        if a is not None:
            text = _text(a)
            url = normalize_url(a["href"], base) if a.get("href") else None
        else:
            text = _collapse(" ".join(str(s) for s in li.find_all(string=True, recursive=False)))
            url = None
        children = []
        for u in nested:
            children.extend(_nav_from_ul(u, base))
        if text or url or children:
            items.append({"text": text, "url": url, "children": children})
    return items


def extract_nav(html: str, page_url: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    root = soup.select_one("header nav") or soup.find("nav") or soup.find("header")
    if root is None:
        return []
    top_uls = [u for u in root.find_all("ul")
               if not any(p is not root and root in p.parents for p in u.find_parents("ul"))]
    if top_uls:
        out = []
        for u in top_uls:
            out.extend(_nav_from_ul(u, page_url))
        return out
    out = []
    for a in root.find_all("a"):
        out.append({"text": _text(a),
                    "url": normalize_url(a["href"], page_url) if a.get("href") else None,
                    "children": []})
    return out
