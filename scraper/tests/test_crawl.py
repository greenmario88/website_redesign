import gzip
import json
from pathlib import Path

import requests
from requests.structures import CaseInsensitiveDict

from scraper.crawl import crawl, discover_sitemap_urls, parse_sitemap
from scraper.fetch import Fetcher
from scraper.media import MediaStore, download_url_for, safe_filename

FIX = Path(__file__).parent / "fixtures"
ORIGIN = "https://candidpixelsbooth.com"


class FakeResponse:
    def __init__(self, url, status, headers, body):
        self.url = url
        self.status_code = status
        self.headers = CaseInsensitiveDict(headers)
        self.content = body
        self.text = body.decode("utf-8", errors="replace")
        self.encoding = "utf-8"
        self.apparent_encoding = "utf-8"

    def iter_content(self, chunk_size=1024):
        for i in range(0, len(self.content), chunk_size):
            yield self.content[i:i + chunk_size]

    def close(self):
        pass


class FakeSession:
    def __init__(self, routes):
        self.routes = routes
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        if url not in self.routes:
            return FakeResponse(url, 404, {}, b"not found")
        item = self.routes[url]
        if callable(item):
            return item(url)
        status, headers, body = item[:3]
        final = item[3] if len(item) > 3 and item[3] else url
        if final != url and kwargs.get("allow_redirects") is False:
            # behave like a real server: answer with a redirect the client must follow
            return FakeResponse(url, 301, {"Location": final}, b"")
        return FakeResponse(final, status, headers, body)


def html(body, head=""):
    return (200, {"Content-Type": "text/html; charset=utf-8"},
            f"<html><head><title>T</title>{head}</head><body><main>{body}</main></body></html>".encode())


def make_fetcher(routes):
    return Fetcher(delay=0, session=FakeSession(routes), sleep=lambda s: None)


def site_routes():
    home = html(
        """<h1>Home</h1><p>Hello world</p>
        <a href="/about">About</a> <a href="/private">Private</a> <a href="/old">Old</a>
        <a href="/files/menu.pdf">Menu</a> <a href="https://other.com/page">Other</a>
        <a href="/contact?utm_source=x">Contact</a>
        <img src="https://images.squarespace-cdn.com/a.jpg" alt="A">
        <img src="/img/same1.jpg"><img src="/img/same2.jpg">
        <img src="https://unknown-host.example/x.jpg">""",
        head='<link rel="canonical" href="https://candidpixelsbooth.com/">')
    return {
        f"{ORIGIN}/robots.txt": (200, {}, b"User-agent: *\nDisallow: /private\nSitemap: " + ORIGIN.encode() + b"/sitemap_index.xml\n"),
        f"{ORIGIN}/sitemap_index.xml": (200, {}, (FIX / "sitemap_index.xml").read_bytes()),
        f"{ORIGIN}/sitemap_pages.xml": (200, {}, (FIX / "sitemap_pages.xml").read_bytes()),
        f"{ORIGIN}/": home,
        f"{ORIGIN}/about": html("<h1>About</h1><p>About us</p>"),
        f"{ORIGIN}/contact": html("<h1>Contact</h1><p>Call (512) 555-0000</p>"),
        f"{ORIGIN}/old": (200, {"Content-Type": "text/html"}, b"<html><body><main><p>about</p></main></body></html>", f"{ORIGIN}/about"),
        f"{ORIGIN}/private": html("<p>secret</p>"),
        "https://other.com/page": html("<p>other</p>"),
        f"{ORIGIN}/files/menu.pdf": (200, {"Content-Type": "application/pdf"}, b"%PDF-1.4 menu"),
        "https://images.squarespace-cdn.com/a.jpg": (200, {"Content-Type": "image/jpeg"}, b"JPEGDATA-A"),
        f"{ORIGIN}/img/same1.jpg": (200, {"Content-Type": "image/jpeg"}, b"IDENTICAL"),
        f"{ORIGIN}/img/same2.jpg": (200, {"Content-Type": "image/jpeg"}, b"IDENTICAL"),
        "https://unknown-host.example/x.jpg": (200, {"Content-Type": "image/jpeg"}, b"NOPE"),
    }


def test_parse_sitemap():
    pages, children = parse_sitemap((FIX / "sitemap_pages.xml").read_text())
    assert pages == ["https://candidpixelsbooth.com/", "https://www.candidpixelsbooth.com/about/",
                     "https://candidpixelsbooth.com/contact"] and children == []
    pages, children = parse_sitemap((FIX / "sitemap_index.xml").read_text())
    assert pages == [] and children == ["https://candidpixelsbooth.com/sitemap_pages.xml"]
    assert parse_sitemap("<urlset><url><loc>") == ([], [])


def test_discover_gzip_and_missing():
    gz = gzip.compress((FIX / "sitemap_pages.xml").read_bytes())
    f = make_fetcher({f"{ORIGIN}/sitemap.xml": (200, {}, gz)})
    assert discover_sitemap_urls(f, ORIGIN + "/") == [
        "https://candidpixelsbooth.com/", "https://candidpixelsbooth.com/about", "https://candidpixelsbooth.com/contact"]
    assert discover_sitemap_urls(make_fetcher({}), ORIGIN + "/") == []


def test_crawl_end_to_end(tmp_path):
    fetcher = make_fetcher(site_routes())
    site = crawl(tmp_path, fetcher=fetcher)

    assert [p["url"] for p in site["pages"]] == [f"{ORIGIN}/", f"{ORIGIN}/about", f"{ORIGIN}/contact"]
    assert sorted(p.name for p in (tmp_path / "pages").glob("*.json")) == ["about.json", "contact.json", "index.json"]
    assert sorted(p.name for p in (tmp_path / "pages").glob("*.md")) == ["about.md", "contact.md", "index.md"]
    assert sorted(p.name for p in (tmp_path / "raw").glob("*.html")) == ["about.html", "contact.html", "index.html"]
    idx = json.loads((tmp_path / "pages/index.json").read_text(encoding="utf-8"))
    assert idx["final_url"] == f"{ORIGIN}/" and idx["slug"] == "index" and idx["status_code"] == 200
    assert idx["duplicate_of"] is None and idx["fetched_at"].endswith("+00:00")
    assert "Hello world" in (tmp_path / "pages/index.md").read_text()
    assert next(p for p in site["pages"] if p["slug"] == "about")["in_sitemap"] is True

    # robots / offsite
    assert site["skipped_robots"] == [f"{ORIGIN}/private"]
    assert f"{ORIGIN}/private" not in fetcher.requests_made
    assert "https://other.com/page" not in fetcher.requests_made
    assert fetcher.requests_made.count(f"{ORIGIN}/robots.txt") == 1
    # redirect to saved page: saved once
    assert len([p for p in site["pages"] if p["url"] == f"{ORIGIN}/about"]) == 1
    assert site["errors"] == []
    assert site["sitemap_urls"] == sorted([f"{ORIGIN}/", f"{ORIGIN}/about", f"{ORIGIN}/contact"])

    # media
    manifest = json.loads((tmp_path / "media/manifest.json").read_text())
    files = {m["file"]: m for m in manifest}
    assert set(files) == {"menu.pdf", "a.jpg", "same1.jpg"}
    assert files["same1.jpg"]["aliases"] == [f"{ORIGIN}/img/same2.jpg"]
    assert (tmp_path / "media/menu.pdf").read_bytes() == b"%PDF-1.4 menu"
    assert not (tmp_path / "media/same2.jpg").exists()
    assert site["offsite_media_skipped"] == ["https://unknown-host.example/x.jpg"]
    assert site["media_count"] == 3 and site["media_bytes"] == len(b"%PDF-1.4 menu") + len(b"JPEGDATA-A") + len(b"IDENTICAL")
    assert idx["images"][0]["local"] == "media/a.jpg"
    assert "![A](../media/a.jpg)" in (tmp_path / "pages/index.md").read_text()

    # re-run: media not re-downloaded
    fetcher2 = make_fetcher(site_routes())
    crawl(tmp_path, fetcher=fetcher2)
    for u in fetcher2.requests_made:
        assert not u.endswith((".jpg", ".pdf")), u
    assert len(json.loads((tmp_path / "media/manifest.json").read_text())) == 3


def test_site_json_info(tmp_path):
    routes = site_routes()
    routes[f"{ORIGIN}/"] = html(
        '<h1>Home</h1><p>x</p>',
        head='<script type="application/ld+json">{"@type":"LocalBusiness","name":"Biz"}</script>'
    )
    body = routes[f"{ORIGIN}/"][2].decode().replace(
        "<main>", '<header><nav><ul><li><a href="/about">About</a></li></ul></nav></header>'
                  '<main>').replace(
        "</main>", '</main><footer>Call 512-555-1234 <a href="mailto:a@b.co">m</a>'
                   '<a href="https://instagram.com/biz">ig</a></footer>')
    routes[f"{ORIGIN}/"] = (200, {"Content-Type": "text/html"}, body.encode())
    site = crawl(tmp_path, fetcher=make_fetcher(routes))
    assert site["business_name"] == "Biz"
    assert site["phones"] == ["512-555-1234"]
    assert site["emails"] == ["a@b.co"]
    assert site["social"] == {"instagram": "https://instagram.com/biz"}
    assert site["nav"] == [{"text": "About", "url": f"{ORIGIN}/about", "children": []}]


def test_max_pages_truncated(tmp_path):
    site = crawl(tmp_path, max_pages=1, fetcher=make_fetcher(site_routes()))
    assert len(site["pages"]) == 1 and site["truncated"] > 0


def test_non_html_content_type_goes_to_media(tmp_path):
    routes = site_routes()
    routes[f"{ORIGIN}/about"] = (200, {"Content-Type": "application/octet-stream"}, b"BIN")
    routes[f"{ORIGIN}/old"] = (200, {"Content-Type": "application/octet-stream"}, b"BIN2")
    site = crawl(tmp_path, fetcher=make_fetcher(routes))
    assert f"{ORIGIN}/about" not in [p["url"] for p in site["pages"]]
    assert any(m["url"] == f"{ORIGIN}/about" for m in json.loads((tmp_path / "media/manifest.json").read_text()))


def test_404_recorded_not_retried():
    f = make_fetcher({})
    assert f.get(f"{ORIGIN}/nope") is None
    assert f.requests_made == [f"{ORIGIN}/nope"]


def test_retry_backoff_and_retry_after():
    sleeps, state = [], {"n": 0}

    def flaky(url):
        state["n"] += 1
        if state["n"] == 1:
            return FakeResponse(url, 503, {}, b"")
        if state["n"] == 2:
            return FakeResponse(url, 429, {"Retry-After": "99"}, b"")
        return FakeResponse(url, 200, {}, b"ok")

    f = Fetcher(delay=0, session=FakeSession({f"{ORIGIN}/x": flaky}), sleep=sleeps.append)
    assert f.get(f"{ORIGIN}/x").content == b"ok"
    assert [s for s in sleeps if s >= 1] == [1.0, 30.0]
    assert len(f.requests_made) == 3


def test_retry_exhausted_and_exceptions():
    class Boom:
        def get(self, url, **kw):
            raise requests.ConnectionError("x")

    sleeps = []
    f = Fetcher(delay=0, session=Boom(), sleep=sleeps.append)
    assert f.get(ORIGIN + "/") is None
    assert len(f.requests_made) == 4 and [s for s in sleeps if s >= 1] == [1.0, 2.0, 4.0]


def test_robots_crawl_delay():
    f = make_fetcher({f"{ORIGIN}/robots.txt": (200, {}, b"User-agent: *\nCrawl-delay: 3\n")})
    assert f.allowed(ORIGIN + "/a")
    assert f.crawl_delay() == 3.0
    assert make_fetcher({}).allowed(ORIGIN + "/a")  # robots 404 -> allow all


def test_media_helpers():
    assert download_url_for("https://static.wixstatic.com/media/abc~mv2.jpg/v1/fill/w_10,h_10/x.jpg") == \
        "https://static.wixstatic.com/media/abc~mv2.jpg"
    assert download_url_for("https://x.com/a.jpg") == "https://x.com/a.jpg"
    assert safe_filename("https://x.com/a%20b%C3%A9.jpg", None) == "a_b_.jpg"
    assert safe_filename("https://x.com/img", "image/jpeg") == "img.jpg"
    assert safe_filename("https://x.com/", None) == "media"
    assert len(safe_filename("https://x.com/" + "a" * 300 + ".png", None)) == 100


def test_media_same_name_different_bytes(tmp_path):
    routes = {"https://images.squarespace-cdn.com/1/a.jpg": (200, {"Content-Type": "image/jpeg"}, b"one"),
              "https://images.squarespace-cdn.com/2/a.jpg": (200, {"Content-Type": "image/jpeg"}, b"two")}
    store = MediaStore(tmp_path, make_fetcher(routes))
    e1 = store.add("https://images.squarespace-cdn.com/1/a.jpg", "p")
    e2 = store.add("https://images.squarespace-cdn.com/2/a.jpg", "p")
    assert e1["file"] == "a.jpg" and e2["file"] == f"a-{e2['sha256'][:8]}.jpg"
