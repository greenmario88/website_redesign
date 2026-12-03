from pathlib import Path

from scraper.extract import (extract_links, extract_nav, extract_page, extract_site_info,
                             extract_style_urls, parse_srcset, pick_largest_srcset)

HTML = (Path(__file__).parent / "fixtures" / "home.html").read_text(encoding="utf-8")
URL = "https://candidpixelsbooth.com/"
BASE = "https://candidpixelsbooth.com/p"


def test_parse_srcset():
    assert parse_srcset("a.jpg 100w, b.jpg 200w", BASE) == [
        ("https://candidpixelsbooth.com/a.jpg", 100.0, "w"), ("https://candidpixelsbooth.com/b.jpg", 200.0, "w")]
    assert parse_srcset("a.jpg 1x, b.jpg 2x,", BASE)[1][1:] == (2.0, "x")
    assert parse_srcset("a.jpg", BASE) == [("https://candidpixelsbooth.com/a.jpg", 1.0, "x")]
    assert parse_srcset("", BASE) == []
    assert parse_srcset("data:image/gif;base64,AAA 1x, b.jpg 2x", BASE) == [
        ("https://candidpixelsbooth.com/b.jpg", 2.0, "x")]
    c = parse_srcset("/f/w_400,h_300,al_c/a.jpg 400w, /f/w_800,h_600,al_c/a.jpg 800w", BASE)
    assert len(c) == 2 and c[0][0].endswith("/f/w_400,h_300,al_c/a.jpg")


def test_pick_largest():
    assert pick_largest_srcset("a.jpg 100w, b.jpg 300w, c.jpg 200w", BASE).endswith("/b.jpg")
    assert pick_largest_srcset("a.jpg 1x, b.jpg 2x", BASE).endswith("/b.jpg")
    assert pick_largest_srcset("a.jpg 2x, b.jpg 2x", BASE).endswith("/b.jpg")
    assert pick_largest_srcset("a.jpg 9x, b.jpg 100w", BASE).endswith("/b.jpg")
    assert pick_largest_srcset("", BASE) is None
    assert pick_largest_srcset("data:image/png;base64,AA", BASE) is None


def test_style_urls():
    s = "background: url('/a.jpg'), url(\"b.png\") , url(c.gif); x: url(data:image/png;base64,AA)"
    assert extract_style_urls(s, BASE) == ["https://candidpixelsbooth.com/a.jpg",
                                           "https://candidpixelsbooth.com/b.png",
                                           "https://candidpixelsbooth.com/c.gif"]


def test_page_meta():
    p = extract_page(HTML, URL)
    assert p["title"] == "Home | Candid Pixels Booth"
    assert p["meta_description"] == "Photo booth rentals."
    assert p["og"]["title"] == "Candid Pixels" and p["og"]["site_name"] == "Candid Pixels Booth"
    assert p["og"]["type"] == "website"
    assert p["canonical"] == "https://candidpixelsbooth.com/"
    assert p["lang"] == "en"
    assert [h["text"] for h in p["headings"]] == ["Welcome to Candid Pixels", "Why us"]
    assert len(p["json_ld"]) == 1 and p["json_ld"][0]["@type"] == "LocalBusiness"


def test_blocks():
    p = extract_page(HTML, URL)
    blocks = p["blocks"]
    types = [b["type"] for b in blocks]
    assert types[:7] == ["heading", "heading", "paragraph", "list", "blockquote", "table", "button"]
    assert blocks[2]["text"] == "We bring the fun to your event."
    assert blocks[3] == {"type": "list", "ordered": False, "items": ["Unlimited prints", "- Custom layouts", "Props"]}
    assert blocks[5]["rows"] == [["Package", "Price"], ["Basic", "$300"]]
    assert blocks[6] == {"type": "button", "text": "Book now", "url": "https://candidpixelsbooth.com/contact"}
    alltext = " ".join(str(b) for b in blocks)
    for bad in ("SCRIPT-TEXT", "NOSCRIPT-TEXT", "HIDDEN-TEXT"):
        assert bad not in alltext
    imgs = [b for b in blocks if b["type"] == "image"]
    assert imgs[0]["url"].endswith("/fill/w_800,h_600,al_c/a.jpg")
    assert imgs[1]["url"].endswith("/img/lazy.jpg")
    assert {"type": "paragraph", "text": "Hero text"} in blocks
    assert {"type": "video", "url": "https://www.youtube.com/embed/abc123"} in blocks


def test_links_images_videos():
    p = extract_page(HTML, URL)
    urls = [l["url"] for l in p["links"]]
    assert "https://candidpixelsbooth.com/services" in urls
    assert not any(u.startswith(("mailto", "tel")) for u in urls)
    assert next(l for l in p["links"] if "instagram" in l["url"])["internal"] is False
    assert next(l for l in p["links"] if l["url"].endswith("/contact"))["internal"] is True
    by = {i["url"].rsplit("/", 1)[-1]: i["source"] for i in p["images"]}
    assert by["og.jpg"] == "og" and by["favicon.ico"] == "icon" and by["logo.png"] == "logo"
    assert by["a.jpg"] == "srcset" and by["lazy.jpg"] == "img" and by["pic-2x.webp"] == "picture"
    assert by["hero.jpg"] == "style" and by["body-bg.jpg"] == "style"
    assert not any(i["url"].startswith("data:") for i in p["images"])
    assert "small.jpg" not in by
    assert p["videos"] == [{"url": "https://www.youtube.com/embed/abc123", "kind": "iframe"}]
    assert p["iframes"] == [{"url": "https://www.google.com/maps/embed?pb=1", "title": "Map"}]


def test_forms():
    f = extract_page(HTML, URL)["forms"]
    assert len(f) == 1 and f[0]["action"] == "https://candidpixelsbooth.com/submit" and f[0]["method"] == "post"
    assert f[0]["fields"] == [{"name": "name", "type": "text", "label": "Your name"},
                              {"name": "email", "type": "email", "label": "Email address"},
                              {"name": "msg", "type": "textarea", "label": "Message"}]


def test_site_info():
    i = extract_site_info(HTML, URL)
    assert i["business_name"] == "Candid Pixels Booth LLC"
    assert i["phones"] == ["+15125551234"]
    assert i["emails"] == ["info@candidpixelsbooth.com", "hello@candidpixelsbooth.com"]
    assert i["social"] == {"instagram": "https://www.instagram.com/candidpixels",
                           "facebook": "https://facebook.com/candidpixels"}
    assert i["address"]["streetAddress"] == "1 Main St"
    assert i["logo"] == "https://candidpixelsbooth.com/img/logo.png"
    assert i["footer_text"].startswith("Call (512) 555-1234")


def test_business_name_fallbacks():
    h = "<html><head><title>Home | My Biz</title></head><body></body></html>"
    assert extract_site_info(h, URL)["business_name"] == "My Biz"
    assert extract_site_info("<html></html>", URL)["business_name"] is None


def test_nav():
    nav = extract_nav(HTML, URL)
    assert [n["text"] for n in nav] == ["Home", "Services", "Contact"]
    assert nav[1]["url"] == "https://candidpixelsbooth.com/services"
    assert [c["text"] for c in nav[1]["children"]] == ["Photo Booth", "Mirror Booth"]
    flat = extract_nav("<nav><a href='/a'>A</a><a href='/b'>B</a></nav>", URL)
    assert [n["url"] for n in flat] == ["https://candidpixelsbooth.com/a", "https://candidpixelsbooth.com/b"]
    assert extract_nav("<body><p>x</p></body>", URL) == []


def test_no_main_and_empty():
    p = extract_page("<html><body><header>H</header><div>Just text</div><footer>F</footer></body></html>", URL)
    assert p["blocks"] == [{"type": "paragraph", "text": "Just text"}]
    p = extract_page("", URL)
    assert p["title"] is None and p["blocks"] == []


def test_links_dedupe():
    l = extract_links('<a href="/a">1</a><a href="/a/">2</a><a href="mailto:x@y.z">m</a>', URL)
    assert l == [{"url": "https://candidpixelsbooth.com/a", "text": "1", "internal": True}]


def test_nav_skips_empty_items():
    nav = extract_nav('<nav><ul><li><a href="/a">A</a></li><li></li></ul></nav>', URL)
    assert [n["text"] for n in nav] == ["A"]
