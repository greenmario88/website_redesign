import copy
import json
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from bs4 import BeautifulSoup

from site_build.build import build
from site_build.config import (BASE_URL, CONTENT_DIR, IMAGE_BUDGET_BYTES,
                               MAX_IMAGE_FILE_BYTES, PAGES)

HTML = [p.out for p in PAGES]


def visible_text(a) -> str:
    """Anchor text with visually-hidden descendants removed, whitespace-normalised, casefolded."""
    c = copy.copy(a)
    for h in c.select(".visually-hidden"):
        h.decompose()
    return " ".join(c.get_text().split()).casefold()
SLUGS = {p.out: p for p in PAGES}


def soup(site: Path, out: str) -> BeautifulSoup:
    return BeautifulSoup((site / out).read_text(encoding="utf-8"), "html.parser")


def test_expected_files(site_dirs):
    for rel in HTML + ["sitemap.xml", "robots.txt", "favicon.ico", "assets/css/styles.css",
                       "assets/js/main.js", "assets/js/pricing.js", "assets/js/builder.js"]:
        assert (site_dirs / rel).is_file(), rel


@pytest.mark.parametrize("out", HTML)
def test_page_basics(site_dirs, out):
    s = soup(site_dirs, out)
    assert s.html["lang"] == "en"
    assert len(s.find_all("title")) == 1 and s.title.get_text().strip()
    assert s.find("meta", attrs={"name": "description"})["content"].strip()
    assert len(s.find_all("h1")) == 1
    assert len(s.select("main#main")) == 1 and len(s.find_all("main")) == 1
    first = s.body.find("a")
    assert "skip-link" in first["class"] and first["href"] == "#main"
    assert s.find("meta", attrs={"name": "viewport"})
    if out != "404.html":
        assert s.find("link", rel="canonical")["href"].startswith(BASE_URL)
    for prop in ("og:title", "og:description", "og:image") + (("og:url",) if out != "404.html" else ()):
        assert s.find("meta", property=prop)["content"], prop


def _local(site: Path, ref: str, page_out: str):
    ref = ref.strip()
    if not ref or ref.startswith(("tel:", "mailto:", "data:", "javascript:")):
        return None
    if ref.startswith(BASE_URL):
        ref = ref[len(BASE_URL):] or "/"
    parts = urlsplit(ref)
    if parts.scheme or parts.netloc:
        return None
    path = parts.path
    if not path:
        return page_out, parts.fragment
    if not path.startswith("/"):
        raise AssertionError(f"non-root-relative link {ref} on {page_out}")
    rel = path.lstrip("/")
    if path.endswith("/"):
        rel += "index.html"
    return rel, parts.fragment


def test_internal_links_resolve(site_dirs):
    for out in HTML:
        s = soup(site_dirs, out)
        refs = []
        for tag, attr in (("a", "href"), ("link", "href"), ("script", "src"), ("img", "src"),
                          ("source", "srcset"), ("img", "srcset")):
            for el in s.find_all(tag, attrs={attr: True}):
                v = el[attr]
                if attr == "srcset":
                    refs += [c.strip().split()[0] for c in v.split(",") if c.strip()]
                else:
                    refs.append(v)
        for el in s.find_all("link", attrs={"imagesrcset": True}):
            refs += [c.strip().split()[0] for c in el["imagesrcset"].split(",")]
        for ref in refs:
            r = _local(site_dirs, ref, out)
            if r is None:
                continue
            rel, frag = r
            target = site_dirs / rel
            assert target.is_file(), f"{out}: {ref} -> {rel} missing"
            if frag:
                assert soup(site_dirs, rel).find(id=frag), f"{out}: #{frag} not in {rel}"


def test_images_have_alt_and_dims(site_dirs):
    for out in HTML:
        s = soup(site_dirs, out)
        for img in s.find_all("img"):
            assert img.has_attr("alt") and img.get("width") and img.get("height"), (out, img)
            if img.find_parent("picture") and not {"tier-badge", "backdrop-thumb__img", "stage__banner-img"} & set(img.get("class") or []):
                assert img["alt"].strip(), (out, img)


def test_no_forbidden_strings(site_dirs):
    for f in site_dirs.rglob("*"):
        if f.suffix in {".html", ".css", ".js", ".xml", ".txt"}:
            t = f.read_text(encoding="utf-8")
            for bad in ("wixstatic", "content/raw", "content/media", "../media", "{{"):
                assert bad not in t, (f.name, bad)


def test_jsonld(site_dirs):
    site = json.loads((CONTENT_DIR / "site.json").read_text(encoding="utf-8"))
    s = soup(site_dirs, "index.html")
    blocks = s.find_all("script", type="application/ld+json")
    assert len(blocks) == 1
    d = json.loads(blocks[0].string)
    assert d["@type"] == "LocalBusiness"
    digits = lambda x: re.sub(r"\D", "", x)[-10:]
    assert digits(d["telephone"]) == digits(site["phones"][0])
    assert d["email"] == site["emails"][0]
    assert d["sameAs"] == [site["social"]["instagram"], site["social"]["facebook"]]
    assert not {"address", "geo", "aggregateRating", "review", "openingHours"} & set(d)
    for out in HTML:
        if out != "index.html":
            assert not soup(site_dirs, out).find_all("script", type="application/ld+json")


def test_pricing_facts(site_dirs):
    s = soup(site_dirs, "pricing/index.html")
    prices = {a["data-package"]: a.select_one(".price").get_text(strip=True)
              for a in s.select("article[data-package]")}
    assert prices == {"bronze": "$400", "silver": "$600", "gold": "$800", "platinum": "$1000",
                      "ready-set-booth": "$250", "your-booth": "$150"}
    assert "price-card--featured" in s.select_one('[data-package="gold"]')["class"]
    for pk in ("ready-set-booth", "your-booth"):
        a = s.select_one(f'[data-package="{pk}"] a.btn')
        assert a["href"] == "/get-in-touch/#book" and not a.has_attr("target")
    bronze = s.select_one('[data-package="bronze"]')
    nested = bronze.select("li > ul")[0]
    assert [li.get_text(strip=True) for li in nested.find_all("li")] == ["Photo", "GIF"]
    silver = s.select_one('[data-package="silver"]')
    assert "All 6 Filters" in silver.select("li > ul")[-1].get_text()


def test_nav(site_dirs):
    keys = {"pricing/index.html": "/pricing/", "services/index.html": "/services/",
            "about-us/index.html": "/about-us/", "get-in-touch/index.html": "/get-in-touch/"}
    for out in HTML:
        s = soup(site_dirs, out)
        links = s.select("#site-nav a")
        assert len(links) == 4
        cta = s.select_one(".site-header a.btn--primary")
        assert visible_text(cta) == "book now"
        assert cta["href"] == "/get-in-touch/#book"
        current = [a["href"] for a in links if a.get("aria-current") == "page"]
        assert current == ([keys[out]] if out in keys else [])
        t = s.select_one(".nav-toggle")
        assert t["aria-controls"] == "site-nav" and t["aria-expanded"] == "false"


def test_sitemap_robots(site_dirs):
    root = ET.fromstring((site_dirs / "sitemap.xml").read_text(encoding="utf-8"))
    locs = [e.text for e in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    assert sorted(locs) == sorted(f"{BASE_URL}{p}" for p in
                                  ["/", "/pricing/", "/services/", "/about-us/", "/get-in-touch/"])
    assert "Sitemap: https://candidpixelsbooth.com/sitemap.xml" in (site_dirs / "robots.txt").read_text()


def test_image_budget(site_dirs):
    files = [f for f in (site_dirs / "assets" / "img").rglob("*") if f.is_file()]
    assert sum(f.stat().st_size for f in files) < IMAGE_BUDGET_BYTES
    assert all(f.stat().st_size < MAX_IMAGE_FILE_BYTES for f in files)


def test_determinism(built_site):
    before = {p: (built_site / p).read_bytes() for p in HTML}
    build(out=built_site)
    assert before == {p: (built_site / p).read_bytes() for p in HTML}


def test_forbidden_content(site_dirs):
    for out in HTML:
        t = soup(site_dirs, out).get_text(" ").lower()
        for bad in ("testimonial", "review", "★", "5 different packages"):
            assert bad not in t, (out, bad)


def test_empty_featured_label_hides_ribbon(tmp_path, monkeypatch):
    from site_build import config
    monkeypatch.setattr(config, "FEATURED_LABEL", "")
    build(out=tmp_path)
    s = soup(tmp_path, "pricing/index.html")
    assert not s.select(".price-card__ribbon") and not s.select(".price-card--featured")
    assert not s.select(".builder-option__ribbon")


def test_build_removes_orphan_images(built_site):
    """Derivatives the build did not write this run (removed ids, changed crop widths) never linger."""
    img = built_site / "assets" / "img"
    before = sorted(p.name for p in img.iterdir())
    orphans = [img / "backdrop-banner-gone-99.jpg", img / "backdrop-banner-gone-99.webp", img / "old-photo-640.png"]
    for o in orphans:
        o.write_bytes(b"x")
    build(out=built_site)
    assert not any(o.exists() for o in orphans)
    assert sorted(p.name for p in img.iterdir()) == before  # favicons and every real derivative kept


def test_orphan_cleanup_only_touches_generated_derivatives_in_assets_img(tmp_path, built_site):
    """The cleanup deletes flat `<name>-<width>.<ext>` files in assets/img that this run did not write, and nothing
    else: not hand-placed files, subfolders, symlinks, other asset folders, files beside assets/, or content/."""
    out = tmp_path / "out"
    shutil.copytree(built_site, out)
    content = tmp_path / "content"
    shutil.copytree(CONTENT_DIR, content, ignore=shutil.ignore_patterns("raw", "pages"))
    outside = tmp_path / "precious"
    outside.mkdir()
    (outside / "keep-640.png").write_bytes(b"x")
    img = out / "assets" / "img"
    keep = [img / "hand-placed.txt", img / "README", img / "sub" / "old-640.png", out / "assets" / "other-640.png",
            out / "notes-640.png", content / "vendor" / "stray-640.png", outside / "keep-640.png"]
    (img / "sub").mkdir()
    for k in keep:
        k.write_bytes(b"x")
    (img / "linked-640.png").symlink_to(outside / "keep-640.png")
    (img / "linkdir-640").symlink_to(outside, target_is_directory=True)
    gone = img / "backdrop-gone-640.webp"
    gone.write_bytes(b"x")
    before = {p.relative_to(content): p.read_bytes() for p in content.rglob("*") if p.is_file() and p.name != "stray-640.png"}
    build(out=out, content=content)
    assert not gone.exists()
    assert all(k.exists() for k in keep), [k for k in keep if not k.exists()]
    assert (img / "linked-640.png").is_symlink() and (img / "linkdir-640").is_symlink() and (outside / "keep-640.png").exists()
    assert {p.relative_to(content): p.read_bytes() for p in content.rglob("*")
            if p.is_file() and p.name != "stray-640.png"} == before  # content/ untouched
