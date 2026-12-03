"""Crawl orchestration and output writing."""
import gzip
import json
import logging
import xml.etree.ElementTree as ET
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from . import __version__
from .config import DEFAULT_MAX_PAGES, START_URL
from .extract import extract_nav, extract_page, extract_site_info
from .fetch import Fetcher
from .media import MediaStore
from .render import page_to_markdown
from .urls import is_probably_html, is_site_host, normalize_url, slugify_path, unique_slug

log = logging.getLogger(__name__)
HTML_TYPES = ("text/html", "application/xhtml+xml")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_sitemap(xml_text: str) -> tuple[list[str], list[str]]:
    try:
        root = ET.fromstring(xml_text)
    except (ET.ParseError, ValueError):
        return [], []
    kind = _local(root.tag)
    child_tag = {"urlset": "url", "sitemapindex": "sitemap"}.get(kind)
    if child_tag is None:
        return [], []
    locs = []
    for child in root:
        if _local(child.tag) != child_tag:
            continue
        for el in child:
            if _local(el.tag) == "loc" and (el.text or "").strip():
                locs.append(el.text.strip())
                break
    return (locs, []) if kind == "urlset" else ([], locs)


def discover_sitemap_urls(fetcher: Fetcher, start_url: str) -> list[str]:
    parts = urlsplit(start_url)
    origin = f"{parts.scheme}://{parts.netloc}"
    candidates = []
    for line in fetcher.robots_lines(start_url):
        if line.lower().startswith("sitemap:"):
            candidates.append(line.split(":", 1)[1].strip())
    candidates += [origin + "/sitemap.xml", origin + "/sitemap_index.xml"]

    visited: set[str] = set()
    found: list[str] = []
    seen: set[str] = set()

    def visit(url: str, depth: int) -> None:
        norm = normalize_url(url)
        if norm is None or norm in visited or depth > 3:
            return
        visited.add(norm)
        if not is_site_host(urlsplit(norm).hostname or ""):
            log.info("ignoring off-site sitemap %s", norm)
            return
        resp = fetcher.get(url, redirect_ok=page_redirect_guard(fetcher))
        if resp is None:
            log.info("sitemap not available: %s", url)
            return
        body = resp.content
        if body[:2] == b"\x1f\x8b":
            try:
                body = gzip.decompress(body)
            except (OSError, EOFError):
                return
        pages, children = parse_sitemap(body.decode("utf-8", errors="replace"))
        for loc in pages:
            n = normalize_url(loc)
            if n and is_site_host(urlsplit(n).hostname or "") and n not in seen:
                seen.add(n)
                found.append(n)
        for child in children:
            visit(child, depth + 1)

    for c in candidates:
        visit(c, 0)
    return found


def _decode(resp) -> str:
    content = resp.content
    ctype = resp.headers.get("Content-Type", "") or ""
    encodings = []
    if "charset" in ctype.lower() and getattr(resp, "encoding", None):
        encodings.append(resp.encoding)
    encodings.append("utf-8")
    try:
        if resp.apparent_encoding:
            encodings.append(resp.apparent_encoding)
    except Exception:  # noqa: BLE001
        pass
    for enc in encodings:
        try:
            return content.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    return content.decode("utf-8", errors="replace")


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def page_redirect_guard(fetcher: Fetcher):
    """Redirect targets for pages/sitemaps must stay on the site and be robots-allowed."""
    def ok(target: str) -> bool:
        return is_site_host(urlsplit(target).hostname or "") and fetcher.allowed(target)
    return ok


def crawl(out_dir: Path, start_url: str = START_URL, max_pages: int = DEFAULT_MAX_PAGES,
          download_media: bool = True, fetcher: Fetcher | None = None) -> dict:
    from .config import DEFAULT_DELAY
    out_dir = Path(out_dir)
    pages_dir, raw_dir, media_dir = out_dir / "pages", out_dir / "raw", out_dir / "media"
    for d in (pages_dir, raw_dir, media_dir):
        d.mkdir(parents=True, exist_ok=True)
    for d in (pages_dir, raw_dir):
        for f in d.iterdir():
            if f.is_file():
                f.unlink()
    fetcher = fetcher or Fetcher(DEFAULT_DELAY)
    store = MediaStore(media_dir, fetcher) if download_media else None

    start_norm = normalize_url(start_url)
    sitemap_urls: list[str] = []
    sitemap_set: set[str] = set()

    queue: deque[str] = deque([start_norm])
    seen = {start_norm}
    referrer = {start_norm: start_norm}

    saved: set[str] = set()
    taken: set[str] = set()
    page_entries: list[dict] = []
    errors: list[dict] = []
    skipped_robots: list[str] = []
    phones: list[str] = []
    emails: list[str] = []
    social: dict[str, str] = {}
    start_info: dict | None = None
    nav: list = []
    logo = {"url": None, "local": None}
    interrupted = False

    def to_media(url: str, ref: str) -> None:
        if store is not None:
            store.add(url, ref)

    def process(url: str) -> None:
        nonlocal start_info, nav, logo
        ref = referrer.get(url, start_norm)
        if not is_probably_html(url):
            to_media(url, ref)
            return
        if not fetcher.allowed(url):
            skipped_robots.append(url)
            return
        resp = fetcher.get(url, redirect_ok=page_redirect_guard(fetcher))
        if resp is None:
            blocked = fetcher.blocked_redirect
            if blocked is None:
                reason = f"fetch failed (status {fetcher.last_status})"
            elif is_site_host(urlsplit(blocked).hostname or ""):
                skipped_robots.append(normalize_url(blocked) or blocked)
                reason = f"redirect to {blocked} disallowed by robots.txt"
            else:
                reason = f"redirected off-site to {blocked} (not fetched)"
            errors.append({"url": url, "reason": reason})
            return
        final_raw = resp.url or url
        if not is_site_host(urlsplit(final_raw).hostname or ""):
            errors.append({"url": url, "reason": "redirected off-site"})
            return
        final = normalize_url(final_raw)
        if final is None:
            errors.append({"url": url, "reason": "bad final url"})
            return
        if final in saved:
            seen.add(final)
            return
        seen.add(final)
        ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if ctype not in HTML_TYPES:
            to_media(final, ref)
            return
        html = _decode(resp)
        page = extract_page(html, final)
        slug = unique_slug(slugify_path(final), taken)

        for link in page["links"]:
            if link["internal"] and link["url"] not in seen:
                seen.add(link["url"])
                referrer[link["url"]] = final
                queue.append(link["url"])

        canonical = page["canonical"]
        duplicate_of = None
        if (canonical and is_site_host(urlsplit(canonical).hostname or "")
                and canonical != final and canonical in saved):
            duplicate_of = canonical

        if store is not None:
            local_by_url: dict[str, str | None] = {}
            for img in page["images"]:
                entry = store.add(img["url"], final)
                img["local"] = f"media/{entry['file']}" if entry else None
                local_by_url[img["url"]] = img["local"]
            for vid in page["videos"]:
                entry = store.add(vid["url"], final) if vid["kind"] in ("video", "source", "embed") else None
                vid["local"] = f"media/{entry['file']}" if entry else None
                local_by_url[vid["url"]] = vid["local"]
            for b in page["blocks"]:
                if b["type"] in ("image", "video"):
                    b["local"] = local_by_url.get(b["url"])
        else:
            for img in page["images"]:
                img["local"] = None
            for vid in page["videos"]:
                vid["local"] = None

        info = extract_site_info(html, final)
        for p in info["phones"]:
            if p not in phones:
                phones.append(p)
        for e in info["emails"]:
            if e not in emails:
                emails.append(e)
        for k, v in info["social"].items():
            social.setdefault(k, v)
        if start_info is None:
            start_info = info
            nav = extract_nav(html, final)
            logo = {"url": info["logo"], "local": None}
            for img in page["images"]:
                if img["url"] == info["logo"]:
                    logo["local"] = img.get("local")
                    break

        record = dict(page)
        record.update({"final_url": final, "slug": slug, "fetched_at": _now(),
                       "status_code": resp.status_code, "duplicate_of": duplicate_of})
        (raw_dir / f"{slug}.html").write_bytes(resp.content)
        (pages_dir / f"{slug}.json").write_text(
            json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (pages_dir / f"{slug}.md").write_text(page_to_markdown(record), encoding="utf-8")
        taken.add(slug)
        saved.add(final)
        page_entries.append({"slug": slug, "url": final, "title": page["title"] or "",
                             "json": f"pages/{slug}.json", "md": f"pages/{slug}.md",
                             "in_sitemap": final in sitemap_set or url in sitemap_set,
                             "duplicate_of": duplicate_of})

    try:
        sitemap_urls = discover_sitemap_urls(fetcher, start_norm)
        sitemap_set.update(sitemap_urls)
        for u in sitemap_urls:
            if u not in seen:
                seen.add(u)
                queue.append(u)
                referrer[u] = start_norm
        while queue and len(saved) < max_pages:
            url = queue.popleft()
            try:
                process(url)
            except Exception as exc:  # noqa: BLE001 - one bad page must not abort the crawl
                log.exception("failed on %s", url)
                errors.append({"url": url, "reason": f"{type(exc).__name__}: {exc}"})
    except KeyboardInterrupt:
        interrupted = True

    truncated = len(queue)
    start_info = start_info or {}
    media_entries = store.entries if store is not None else []
    if store is not None:
        store.save_manifest()
    site = {
        "source": start_norm,
        "crawled_at": _now(),
        "scraper_version": __version__,
        "business_name": start_info.get("business_name"),
        "phones": phones, "emails": emails, "social": social,
        "address": start_info.get("address"),
        "logo": logo,
        "footer_text": start_info.get("footer_text"),
        "nav": nav,
        "pages": sorted(page_entries, key=lambda p: p["url"]),
        "sitemap_urls": sorted(sitemap_urls),
        "skipped_robots": sorted(skipped_robots),
        "errors": errors + (store.errors if store is not None else []),
        "offsite_media_skipped": sorted(store.skipped) if store is not None else [],
        "truncated": truncated,
        "media_count": len(media_entries),
        "media_bytes": sum(e["bytes"] for e in media_entries),
    }
    (out_dir / "site.json").write_text(
        json.dumps(site, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if interrupted:
        raise KeyboardInterrupt
    return site
