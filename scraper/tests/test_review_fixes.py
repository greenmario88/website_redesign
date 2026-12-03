"""Tests for the fixes from the pipeline review: redirects, Retry-After, reserved media names,
Ctrl-C during sitemap discovery, and stale manifest entries."""
import json

import pytest

from scraper.crawl import crawl
from scraper.fetch import parse_retry_after
from scraper.media import MediaStore

from .test_crawl import ORIGIN, FakeResponse, html, make_fetcher

ROBOTS = (200, {"Content-Type": "text/plain"}, b"User-agent: *\nDisallow: /private\n")
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


def redirect(to):
    return (301, {"Location": to}, b"")


def test_redirect_off_site_is_never_requested(tmp_path):
    routes = {
        f"{ORIGIN}/robots.txt": ROBOTS,
        f"{ORIGIN}/": html('<a href="/book">Book</a>'),
        f"{ORIGIN}/book": redirect("https://somebooking.com/candid"),
    }
    fetcher = make_fetcher(routes)
    site = crawl(tmp_path, max_pages=10, fetcher=fetcher)
    assert "https://somebooking.com/candid" not in fetcher.session.calls
    assert [p["slug"] for p in site["pages"]] == ["index"]
    err = next(e for e in site["errors"] if e["url"] == f"{ORIGIN}/book")
    assert "off-site" in err["reason"] and "somebooking.com" in err["reason"]


def test_redirect_into_robots_disallowed_path_is_not_fetched(tmp_path):
    routes = {
        f"{ORIGIN}/robots.txt": ROBOTS,
        f"{ORIGIN}/": html('<a href="/old">Old</a>'),
        f"{ORIGIN}/old": redirect("/private/page"),
        f"{ORIGIN}/private/page": html("<p>secret</p>"),
    }
    fetcher = make_fetcher(routes)
    site = crawl(tmp_path, max_pages=10, fetcher=fetcher)
    assert f"{ORIGIN}/private/page" not in fetcher.session.calls
    assert f"{ORIGIN}/private/page" in site["skipped_robots"]
    assert any("robots" in e["reason"] for e in site["errors"])


def test_on_site_redirect_chain_is_followed_and_logged(tmp_path):
    routes = {
        f"{ORIGIN}/robots.txt": ROBOTS,
        f"{ORIGIN}/": html('<a href="/a">A</a>'),
        f"{ORIGIN}/a": redirect("https://www.candidpixelsbooth.com/b"),
        "https://www.candidpixelsbooth.com/b": redirect(f"{ORIGIN}/c"),
        f"{ORIGIN}/c": html("<h1>C page</h1>"),
    }
    fetcher = make_fetcher(routes)
    site = crawl(tmp_path, max_pages=10, fetcher=fetcher)
    assert "https://www.candidpixelsbooth.com/b" in fetcher.requests_made
    assert f"{ORIGIN}/c" in {p["url"] for p in site["pages"]}
    assert site["errors"] == []


def test_redirect_loop_gives_up():
    routes = {f"{ORIGIN}/x": redirect(f"{ORIGIN}/y"), f"{ORIGIN}/y": redirect(f"{ORIGIN}/x")}
    fetcher = make_fetcher(routes)
    assert fetcher.get(f"{ORIGIN}/x") is None
    assert len(fetcher.session.calls) == 6  # first request + 5 redirects


def test_media_may_redirect_across_cdn_hosts(tmp_path):
    routes = {
        "https://static.wixstatic.com/media/abc.png": redirect("https://cdn.wixstatic.com/abc.png"),
        "https://cdn.wixstatic.com/abc.png": (200, {"Content-Type": "image/png"}, PNG),
    }
    store = MediaStore(tmp_path, make_fetcher(routes))
    entry = store.add("https://static.wixstatic.com/media/abc.png", f"{ORIGIN}/")
    assert entry is not None and (tmp_path / entry["file"]).read_bytes() == PNG


@pytest.mark.parametrize("value,expected", [
    ("5", 5.0), ("120", 30.0), ("-1", 0.0), ("nan", None), ("inf", 30.0),
    ("Wed, 21 Oct 2015 07:28:00 GMT", None), ("", None), (None, None),
])
def test_parse_retry_after(value, expected):
    assert parse_retry_after(value) == expected


@pytest.mark.parametrize("value", ["-1", "nan"])
def test_bad_retry_after_still_retries(value):
    calls = {"n": 0}

    def flaky(url):
        calls["n"] += 1
        if calls["n"] == 1:
            return FakeResponse(url, 503, {"Retry-After": value}, b"")
        return FakeResponse(url, 200, {"Content-Type": "text/plain"}, b"ok")

    fetcher = make_fetcher({f"{ORIGIN}/r": flaky})
    resp = fetcher.get(f"{ORIGIN}/r")
    assert resp is not None and resp.content == b"ok"


def test_media_named_manifest_json_does_not_clobber_manifest(tmp_path):
    url = "https://static.wixstatic.com/files/manifest.json"
    routes = {url: (200, {"Content-Type": "application/json"}, b'{"not": "the manifest"}')}
    store = MediaStore(tmp_path, make_fetcher(routes))
    entry = store.add(url, f"{ORIGIN}/")
    assert entry["file"] != "manifest.json" and entry["file"].startswith("manifest-")
    store.save_manifest()
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert [e["file"] for e in manifest] == [entry["file"]]
    assert (tmp_path / entry["file"]).read_bytes() == b'{"not": "the manifest"}'


def test_ctrl_c_during_sitemap_discovery_still_writes_site_json(tmp_path):
    def interrupt(url):
        raise KeyboardInterrupt

    routes = {f"{ORIGIN}/robots.txt": interrupt}
    with pytest.raises(KeyboardInterrupt):  # re-raised after site.json is written (CLI exits 130)
        crawl(tmp_path, max_pages=10, fetcher=make_fetcher(routes))
    site = json.loads((tmp_path / "site.json").read_text())
    assert site["pages"] == []


def test_stale_manifest_entry_is_replaced_not_duplicated(tmp_path):
    url = "https://static.wixstatic.com/media/abc.png"
    routes = {url: (200, {"Content-Type": "image/png"}, PNG)}
    store = MediaStore(tmp_path, make_fetcher(routes))
    first = store.add(url, f"{ORIGIN}/")
    store.save_manifest()
    (tmp_path / first["file"]).unlink()

    store2 = MediaStore(tmp_path, make_fetcher(routes))
    assert store2.entries == []
    store2.add(url, f"{ORIGIN}/")
    store2.save_manifest()
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert len(manifest) == 1 and (tmp_path / manifest[0]["file"]).exists()
