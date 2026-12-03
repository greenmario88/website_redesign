"""Pure URL helpers (no I/O)."""
import hashlib
import posixpath
import re
from urllib.parse import parse_qsl, unquote, urlencode, urljoin, urlsplit, urlunsplit

from .config import (CANONICAL_SITE_HOST, MEDIA_HOST_SUFFIXES, SITE_HOSTS,
                     TRACKING_PARAMS)

NON_HTML_EXTS = {
    "jpg", "jpeg", "png", "gif", "webp", "avif", "svg", "ico", "bmp", "tif", "tiff",
    "heic", "mp4", "mov", "webm", "m4v", "mp3", "wav", "m4a", "ogg", "pdf", "zip",
    "doc", "docx", "xls", "xlsx", "ppt", "pptx", "css", "js", "json", "xml", "txt",
    "woff", "woff2", "ttf", "eot",
}


def _bare_host(host: str) -> str:
    host = (host or "").strip().lower()
    if host.startswith("[") and "]" in host:
        return host
    return host.split(":", 1)[0]


def is_site_host(host: str) -> bool:
    return _bare_host(host) in SITE_HOSTS


def host_matches(host: str, suffixes) -> bool:
    host = _bare_host(host)
    return any(host == s or host.endswith("." + s) for s in suffixes)


def is_media_host(host: str) -> bool:
    return host_matches(host, MEDIA_HOST_SUFFIXES)


def normalize_url(url: str, base: str | None = None) -> str | None:
    if url is None:
        return None
    url = url.strip()
    if not url or url.startswith("#"):
        return None
    if base:
        url = urljoin(base, url)
    try:
        parts = urlsplit(url)
        scheme = parts.scheme.lower()
        if scheme not in ("http", "https"):
            return None
        host = (parts.hostname or "").lower()
        port = parts.port
    except ValueError:
        return None
    if not host:
        return None
    if (scheme == "http" and port == 80) or (scheme == "https" and port == 443):
        port = None
    if is_site_host(host):
        scheme, host = "https", CANONICAL_SITE_HOST
        if port in (80, 443):
            port = None
    netloc = host if port is None else f"{host}:{port}"
    pairs = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if k not in TRACKING_PARAMS and not k.startswith("utm_")]
    pairs.sort(key=lambda kv: kv[0])
    query = urlencode(pairs)
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    path = posixpath.normpath(path) if path != "/" else "/"
    if path.startswith("//"):
        path = "/" + path.lstrip("/")
    if not path.startswith("/"):
        path = "/" + path
    return urlunsplit((scheme, netloc, path, query, ""))


def is_probably_html(url: str) -> bool:
    path = urlsplit(url).path
    last = path.rsplit("/", 1)[-1]
    if "." not in last:
        return True
    return last.rsplit(".", 1)[-1].lower() not in NON_HTML_EXTS


def _slug_segment(seg: str) -> str:
    seg = re.sub(r"[^a-z0-9-]", "-", seg.lower())
    seg = re.sub(r"-{2,}", "-", seg)
    return seg.strip("-")


def slugify_path(url: str) -> str:
    parts = urlsplit(url)
    path = unquote(parts.path or "/")
    if path == "/" or path == "":
        slug = "index"
    else:
        path = re.sub(r"\.(html|htm|php)$", "", path, flags=re.I)
        segs = [_slug_segment(s) for s in path.split("/") if s]
        slug = "--".join(s for s in segs if s)
    if parts.query:
        suffix = "--q-" + hashlib.sha1(parts.query.encode()).hexdigest()[:8]
        slug = (slug + suffix) if slug else suffix.lstrip("-")
    slug = slug[:120].rstrip("-")
    return slug or "page"


def unique_slug(slug: str, taken: set[str]) -> str:
    if slug not in taken:
        return slug
    n = 2
    while f"{slug}-{n}" in taken:
        n += 1
    return f"{slug}-{n}"
