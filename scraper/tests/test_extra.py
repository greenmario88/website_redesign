"""Gap-filling tests: coder deviations, Wix markup, slug collisions, idempotency, CLI."""
import json

import pytest

from scraper import __main__ as cli
from scraper.crawl import crawl
from scraper.extract import extract_nav, extract_page
from scraper.media import MediaStore
from scraper.tests.test_crawl import ORIGIN, FakeResponse, html, make_fetcher

WIX_ID = "11062b_abc123~mv2.jpg"
WIX_FILL = f"https://static.wixstatic.com/media/{WIX_ID}/v1/fill/w_800,h_600,al_c,q_85/pic.jpg"
WIX_ORIG = f"https://static.wixstatic.com/media/{WIX_ID}"
JPG = {"Content-Type": "image/jpeg"}
URL = ORIGIN + "/"


# ---- decoding -------------------------------------------------------------
def _raw_page(body: bytes, ctype: str, encoding, apparent):
    def make(url):
        r = FakeResponse(url, 200, {"Content-Type": ctype}, body)
        r.encoding, r.apparent_encoding = encoding, apparent
        return r
    return make


def test_utf8_decoded_first_when_no_charset(tmp_path):
    # requests reports ISO-8859-1 for text/html without charset; chardet may guess wrong too
    body = "<html><body><main><p>Café — naïve “quote”</p></main></body></html>".encode()
    f = make_fetcher({f"{ORIGIN}/": _raw_page(body, "text/html", "ISO-8859-1", "windows-1252")})
    crawl(tmp_path, fetcher=f)
    page = json.loads((tmp_path / "pages/index.json").read_text(encoding="utf-8"))
    assert page["blocks"][0]["text"] == "Café — naïve “quote”"
    assert "Ã" not in (tmp_path / "pages/index.md").read_text(encoding="utf-8")


def test_declared_charset_honoured_and_fallback(tmp_path):
    body = "<html><body><main><p>Café</p></main></body></html>".encode("latin-1")
    f = make_fetcher({f"{ORIGIN}/": _raw_page(body, "text/html; charset=ISO-8859-1", "ISO-8859-1", None)})
    crawl(tmp_path, fetcher=f)
    page = json.loads((tmp_path / "pages/index.json").read_text(encoding="utf-8"))
    assert page["blocks"][0]["text"] == "Café"
    # no charset, invalid UTF-8 -> apparent encoding used
    f = make_fetcher({f"{ORIGIN}/": _raw_page(body, "text/html", "ISO-8859-1", "ISO-8859-1")})
    crawl(tmp_path, fetcher=f)
    page = json.loads((tmp_path / "pages/index.json").read_text(encoding="utf-8"))
    assert page["blocks"][0]["text"] == "Café"


# ---- extract: Wix-style markup / deviations -------------------------------
def test_wix_markup_blocks_and_images():
    doc = f"""<html><body><header><nav><ul><li><a href="/a">A</a></li><li></li><li> </li></ul></nav></header>
    <main><div data-mesh-id="x"><div><h2>Our packages</h2></div>
    <div><span>Unlimited prints</span></div>
    <wow-image><img src="{WIX_FILL}" alt="Booth" srcset="{WIX_FILL} 800w, https://static.wixstatic.com/media/{WIX_ID}/v1/fill/w_1600,h_1200,al_c/pic.jpg 1600w"></wow-image>
    <div style="background-image:url('{WIX_FILL}')"><p>Over image</p></div>
    </div></main></body></html>"""
    p = extract_page(doc, URL)
    types = [b["type"] for b in p["blocks"]]
    assert types[:2] == ["heading", "paragraph"]
    assert p["blocks"][1]["text"] == "Unlimited prints"
    imgs = [i["url"] for i in p["images"]]
    assert imgs[0].endswith("w_1600,h_1200,al_c/pic.jpg")  # comma-bearing URL kept, largest chosen
    assert all(u.startswith("https://static.wixstatic.com/media/") for u in imgs)
    assert [n["text"] for n in extract_nav(doc, URL)] == ["A"]  # empty li dropped


def test_form_controls_not_emitted_as_text():
    doc = """<html><body><main><h1>Contact</h1><p>Write us</p>
    <form action="/send" method="POST"><label for="n">Your name</label><input id="n" name="name" type="text">
    <label>Msg <textarea name="msg"></textarea></label><select name="s"><option>One</option></select>
    <input type="hidden" name="h" value="x"><input type="submit" value="Go"></form></main></body></html>"""
    p = extract_page(doc, URL)
    texts = " ".join(b.get("text", "") + " ".join(b.get("items", [])) for b in p["blocks"])
    for noise in ("Your name", "One", "Msg", "Go"):
        assert noise not in texts
    assert p["forms"][0]["method"] == "post"
    assert [f["name"] for f in p["forms"][0]["fields"]] == ["name", "msg", "s"]
    assert p["forms"][0]["fields"][0]["label"] == "Your name"


# ---- media ----------------------------------------------------------------
def test_wix_downloads_original_and_records_both(tmp_path):
    f = make_fetcher({WIX_ORIG: (200, JPG, b"ORIG")})
    e = MediaStore(tmp_path, f).add(WIX_FILL, "p")
    assert f.requests_made == [WIX_ORIG]
    assert e["url"] == WIX_FILL and e["download_url"] == WIX_ORIG
    assert e["file"] == WIX_ID.replace("~", "_")
    assert (tmp_path / e["file"]).read_bytes() == b"ORIG"


def test_wix_variants_dedupe_to_one_download(tmp_path):
    other = WIX_FILL.replace("w_800,h_600", "w_100,h_100")
    f = make_fetcher({WIX_ORIG: (200, JPG, b"ORIG")})
    store = MediaStore(tmp_path, f)
    e1, e2 = store.add(WIX_FILL, "p1"), store.add(other, "p2")
    assert e1["file"] == e2["file"] and f.requests_made == [WIX_ORIG]
    assert e1["pages"] == ["p1", "p2"] and len(store.entries) == 1


def test_wix_falls_back_to_as_found_url(tmp_path):
    f = make_fetcher({WIX_FILL: (200, JPG, b"RESIZED")})  # original 404s
    e = MediaStore(tmp_path, f).add(WIX_FILL, "p")
    assert f.requests_made == [WIX_ORIG, WIX_FILL]
    assert e["download_url"] == WIX_FILL and (tmp_path / e["file"]).read_bytes() == b"RESIZED"


def test_media_failure_recorded_not_raised(tmp_path):
    store = MediaStore(tmp_path, make_fetcher({}))
    assert store.add("https://images.squarespace-cdn.com/gone.jpg", "p") is None
    assert store.errors and store.errors[0]["url"].endswith("gone.jpg")
    assert not [p for p in tmp_path.iterdir() if p.name.startswith(".tmp")]


def test_oversize_media_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr("scraper.media.MAX_MEDIA_BYTES", 5)
    f = make_fetcher({"https://images.squarespace-cdn.com/big.jpg": (200, JPG, b"123456789")})
    store = MediaStore(tmp_path, f)
    assert store.add("https://images.squarespace-cdn.com/big.jpg", "p") is None
    assert "too large" in store.errors[0]["reason"]
    assert [p.name for p in tmp_path.iterdir()] == []  # temp file cleaned


def test_robots_blocked_media_recorded_in_errors(tmp_path):
    routes = {
        f"{ORIGIN}/robots.txt": (200, {}, b"User-agent: *\nDisallow: /private\n"),
        f"{ORIGIN}/": html('<p>hi</p><img src="/private/pic.jpg"><img src="/ok/pic2.jpg">'),
        f"{ORIGIN}/private/pic.jpg": (200, JPG, b"SECRET"),
        f"{ORIGIN}/ok/pic2.jpg": (200, JPG, b"OK"),
    }
    f = make_fetcher(routes)
    site = crawl(tmp_path, fetcher=f)
    assert f"{ORIGIN}/private/pic.jpg" not in f.requests_made
    assert {"url": f"{ORIGIN}/private/pic.jpg", "reason": "disallowed by robots.txt"} in site["errors"]
    assert [m["file"] for m in json.loads((tmp_path / "media/manifest.json").read_text())] == ["pic2.jpg"]
    idx = json.loads((tmp_path / "pages/index.json").read_text(encoding="utf-8"))
    assert [i["local"] for i in idx["images"]] == [None, "media/pic2.jpg"]


def test_wix_page_crawl_end_to_end(tmp_path):
    routes = {
        f"{ORIGIN}/": html(f'<h1>Hi</h1><img src="{WIX_FILL}" alt="Booth">'),
        WIX_ORIG: (200, JPG, b"ORIG"),
    }
    f = make_fetcher(routes)
    site = crawl(tmp_path, fetcher=f)
    idx = json.loads((tmp_path / "pages/index.json").read_text(encoding="utf-8"))
    assert idx["images"][0]["local"] == "media/" + WIX_ID.replace("~", "_")
    assert site["media_count"] == 1 and site["errors"] == []
    assert f"![Booth](../media/{WIX_ID.replace('~', '_')})" in (tmp_path / "pages/index.md").read_text()


# ---- slugs / idempotency --------------------------------------------------
def test_slug_collisions(tmp_path):
    routes = {
        f"{ORIGIN}/": html('<a href="/About">1</a><a href="/about">2</a><a href="/about-">3</a><a href="/a/b">4</a><a href="/a%20b">5</a>'),
        f"{ORIGIN}/About": html("<p>upper</p>"),
        f"{ORIGIN}/about": html("<p>lower</p>"),
        f"{ORIGIN}/about-": html("<p>dash</p>"),
    }
    site = crawl(tmp_path, fetcher=make_fetcher(routes))
    slugs = [p["slug"] for p in site["pages"]]
    assert len(slugs) == len(set(slugs)) == 4
    assert {"about", "about-2", "about-3"} <= set(slugs)
    for s in slugs:  # every slug has its three files, with content matching its URL
        assert (tmp_path / f"pages/{s}.json").exists() and (tmp_path / f"pages/{s}.md").exists()
        assert (tmp_path / f"raw/{s}.html").exists()
    by_url = {p["url"]: p["slug"] for p in site["pages"]}
    j = json.loads((tmp_path / f"pages/{by_url[ORIGIN + '/about']}.json").read_text(encoding="utf-8"))
    assert j["blocks"][0]["text"] == "lower"


def test_rerun_idempotent_and_clears_stale(tmp_path):
    from scraper.tests.test_crawl import site_routes
    crawl(tmp_path, fetcher=make_fetcher(site_routes()))
    (tmp_path / "pages/stale.json").write_text("{}")
    (tmp_path / "raw/stale.html").write_text("x")

    def snapshot():
        s = json.loads((tmp_path / "site.json").read_text(encoding="utf-8"))
        s.pop("crawled_at")
        pages = {}
        for p in sorted((tmp_path / "pages").iterdir()):
            txt = p.read_text(encoding="utf-8")
            if p.suffix == ".json":
                d = json.loads(txt)
                d.pop("fetched_at", None)
                txt = json.dumps(d, sort_keys=True)
            pages[p.name] = txt
        return s, pages, (tmp_path / "media/manifest.json").read_text(), \
            sorted(p.name for p in (tmp_path / "media").iterdir())

    first = snapshot()
    # stale file was removed by the 2nd run? snapshot taken before -> re-run then compare
    crawl(tmp_path, fetcher=make_fetcher(site_routes()))
    assert not (tmp_path / "pages/stale.json").exists() and not (tmp_path / "raw/stale.html").exists()
    second = snapshot()
    first[1].pop("stale.json")
    assert first == second


def test_rerun_keeps_media_deletes_nothing(tmp_path):
    from scraper.tests.test_crawl import site_routes
    crawl(tmp_path, fetcher=make_fetcher(site_routes()))
    before = {p.name: p.read_bytes() for p in (tmp_path / "media").iterdir()}
    crawl(tmp_path, fetcher=make_fetcher(site_routes()), download_media=False)
    assert {p.name: p.read_bytes() for p in (tmp_path / "media").iterdir()} == before


def test_keyboard_interrupt_writes_site_json(tmp_path):
    def boom(url):
        raise KeyboardInterrupt
    routes = {f"{ORIGIN}/": html('<a href="/x">x</a>'), f"{ORIGIN}/x": boom}
    with pytest.raises(KeyboardInterrupt):
        crawl(tmp_path, fetcher=make_fetcher(routes))
    site = json.loads((tmp_path / "site.json").read_text(encoding="utf-8"))
    assert [p["slug"] for p in site["pages"]] == ["index"]


# ---- CLI ------------------------------------------------------------------
@pytest.mark.parametrize("delay", ["0", "0.49", "-1"])
def test_cli_rejects_low_delay(delay, monkeypatch):
    monkeypatch.setattr(cli, "crawl", lambda *a, **k: pytest.fail("must not crawl"))
    with pytest.raises(SystemExit) as e:
        cli.main(["--delay", delay])
    assert e.value.code == 2


def test_cli_accepts_min_delay_and_exit_codes(monkeypatch, tmp_path, capsys):
    seen = {}

    def fake_crawl(out, **kw):
        seen.update(kw, out=out)
        return {"pages": [{}], "media_count": 2, "media_bytes": 1048576, "errors": [], "truncated": 0}

    monkeypatch.setattr(cli, "crawl", fake_crawl)
    assert cli.main(["--delay", "0.5", "--out", str(tmp_path), "--no-media", "--max-pages", "7"]) == 0
    assert seen["download_media"] is False and seen["max_pages"] == 7
    assert seen["fetcher"].delay == 0.5
    assert "pages saved: 1" in capsys.readouterr().out

    monkeypatch.setattr(cli, "crawl", lambda *a, **k: {"pages": [], "media_count": 0, "media_bytes": 0,
                                                      "errors": [{}], "truncated": 0})
    assert cli.main(["--out", str(tmp_path)]) == 1

    def interrupt(*a, **k):
        raise KeyboardInterrupt
    monkeypatch.setattr(cli, "crawl", interrupt)
    assert cli.main(["--out", str(tmp_path)]) == 130


def test_cli_rejects_offsite_start_url(monkeypatch):
    monkeypatch.setattr(cli, "crawl", lambda *a, **k: pytest.fail("must not crawl"))
    with pytest.raises(SystemExit) as e:
        cli.main(["--start-url", "https://example.com/"])
    assert e.value.code == 2
    cli.main  # www host is accepted by the validator
    monkeypatch.setattr(cli, "crawl", lambda *a, **k: {"pages": [{}], "media_count": 0, "media_bytes": 0,
                                                      "errors": [], "truncated": 0})
    assert cli.main(["--start-url", "https://www.candidpixelsbooth.com/x"]) == 0
