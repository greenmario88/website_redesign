"""Media download with dedupe and a manifest."""
import hashlib
import json
import logging
import mimetypes
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

from .config import MAX_MEDIA_BYTES
from .fetch import Fetcher
from .urls import is_media_host, is_site_host, normalize_url

log = logging.getLogger(__name__)
_WIX_RE = re.compile(r"^/media/([^/]+)/v1/")


def download_url_for(url: str) -> str:
    parts = urlsplit(url)
    if (parts.hostname or "").lower() == "static.wixstatic.com":
        m = _WIX_RE.match(parts.path)
        if m:
            return f"https://static.wixstatic.com/media/{m.group(1)}"
    return url


def safe_filename(url: str, content_type: str | None) -> str:
    seg = unquote(urlsplit(url).path.rsplit("/", 1)[-1])
    seg = re.sub(r"[^A-Za-z0-9._-]", "_", seg)
    stem, ext = os.path.splitext(seg)
    if not seg or not stem:
        stem, ext = (stem or "media"), ext
    if not ext and content_type:
        guessed = mimetypes.guess_extension(content_type.split(";")[0].strip().lower())
        if guessed:
            ext = ".jpg" if guessed == ".jpe" else guessed
    stem = stem[: max(1, 100 - len(ext))]
    return stem + ext


RESERVED_NAMES = {"manifest.json"}


class MediaStore:
    def __init__(self, media_dir: Path, fetcher: Fetcher):
        self.media_dir = Path(media_dir)
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self.fetcher = fetcher
        self.skipped: list[str] = []
        self.errors: list[dict] = []
        self.entries: list[dict] = []
        self._by_url: dict[str, dict] = {}
        self._by_sha: dict[str, dict] = {}
        manifest = self.media_dir / "manifest.json"
        if manifest.exists():
            try:
                self.entries = json.loads(manifest.read_text(encoding="utf-8"))
            except ValueError:
                self.entries = []
        # Drop entries whose file is gone (deleted by hand); they get re-downloaded.
        self.entries = [e for e in self.entries
                        if isinstance(e, dict) and e.get("file")
                        and (self.media_dir / e["file"]).is_file()]
        for e in self.entries:
            self._index(e)

    def _index(self, entry: dict) -> None:
        for u in [entry.get("url"), entry.get("download_url"), *entry.get("aliases", [])]:
            if u:
                self._by_url[u] = entry
        self._by_sha[entry["sha256"]] = entry

    def _note_page(self, entry: dict, page: str) -> None:
        if page and page not in entry["pages"]:
            entry["pages"].append(page)

    def _error(self, url: str, reason: str) -> None:
        log.warning("media %s: %s", url, reason)
        self.errors.append({"url": url, "reason": reason})

    def add(self, url: str, referrer_page: str) -> dict | None:
        norm = normalize_url(url)
        if norm is None:
            return None
        host = urlsplit(norm).hostname or ""
        site = is_site_host(host)
        if not site and not is_media_host(host):
            if norm not in self.skipped:
                self.skipped.append(norm)
            return None
        dl = download_url_for(norm)
        for key in (norm, dl):
            entry = self._by_url.get(key)
            if entry and (self.media_dir / entry["file"]).exists():
                self._note_page(entry, referrer_page)
                return entry
        if site and not self.fetcher.allowed(norm):
            self._error(norm, "disallowed by robots.txt")
            return None
        try:
            return self._download(norm, dl, referrer_page)
        except Exception as exc:  # noqa: BLE001 - never abort the crawl
            self._error(norm, f"{type(exc).__name__}: {exc}")
            return None

    def _download(self, norm: str, dl: str, referrer_page: str) -> dict | None:
        resp = self.fetcher.get(dl, stream=True, redirect_ok=self.fetcher.allowed)
        if resp is None and dl != norm:
            resp = self.fetcher.get(norm, stream=True, redirect_ok=self.fetcher.allowed)
            dl = norm
        if resp is None:
            self._error(norm, "download failed")
            return None
        tmp_path = None
        try:
            try:
                length = int(resp.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            if length > MAX_MEDIA_BYTES:
                self._error(norm, f"file too large ({length} bytes)")
                return None
            sha, size = hashlib.sha256(), 0
            fd, tmp_path = tempfile.mkstemp(dir=self.media_dir, prefix=".tmp-")
            with os.fdopen(fd, "wb") as fh:
                for chunk in resp.iter_content(65536):
                    if not chunk:
                        continue
                    size += len(chunk)
                    if size > MAX_MEDIA_BYTES:
                        self._error(norm, "file too large (streamed)")
                        return None
                    sha.update(chunk)
                    fh.write(chunk)
            digest = sha.hexdigest()
            ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip() or None
            existing = self._by_sha.get(digest)
            if existing and (self.media_dir / existing["file"]).exists():
                for u in (norm, dl):
                    if u != existing["url"] and u != existing["download_url"] and u not in existing["aliases"]:
                        existing["aliases"].append(u)
                    self._by_url[u] = existing
                self._note_page(existing, referrer_page)
                return existing
            name = safe_filename(dl, ctype)
            if name in RESERVED_NAMES or name.startswith(".") or (self.media_dir / name).exists():
                stem, ext = os.path.splitext(name)
                name = f"{stem}-{digest[:8]}{ext}"
            os.chmod(tmp_path, 0o644)  # mkstemp creates 0600 files
            os.replace(tmp_path, self.media_dir / name)
            tmp_path = None
            entry = {"file": name, "url": norm, "download_url": dl, "aliases": [],
                     "sha256": digest, "bytes": size, "content_type": ctype,
                     "pages": [referrer_page] if referrer_page else []}
            self.entries.append(entry)
            self._index(entry)
            self._by_url[norm] = entry
            return entry
        finally:
            resp.close()
            if tmp_path and os.path.exists(tmp_path):
                os.unlink(tmp_path)

    def save_manifest(self) -> None:
        data = sorted(self.entries, key=lambda e: e["file"])
        (self.media_dir / "manifest.json").write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
