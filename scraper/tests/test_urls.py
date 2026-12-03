from scraper.urls import (host_matches, is_media_host, is_probably_html, is_site_host,
                          normalize_url, slugify_path, unique_slug)


def test_site_host():
    assert is_site_host("WWW.CandidPixelsBooth.com")
    assert is_site_host("candidpixelsbooth.com:443")
    assert not is_site_host("evil.com")


def test_host_variants_collapse():
    want = "https://candidpixelsbooth.com/about"
    for u in ["https://www.candidpixelsbooth.com/about/", "http://candidpixelsbooth.com/about",
              "https://CandidPixelsBooth.com:443/about#team", "http://www.candidpixelsbooth.com:80/about/?utm_source=a&fbclid=b"]:
        assert normalize_url(u) == want


def test_query():
    assert normalize_url("https://candidpixelsbooth.com/b?page=2&utm_medium=x&a=1&ref=z") == \
        "https://candidpixelsbooth.com/b?a=1&page=2"
    assert normalize_url("https://candidpixelsbooth.com/b?x=") == "https://candidpixelsbooth.com/b?x="


def test_none_cases():
    for u in ["", "  ", "#", "#top", "mailto:a@b.c", "tel:555", "javascript:void(0)", "data:x", "sms:1"]:
        assert normalize_url(u) is None


def test_relative_and_dotdot():
    base = "https://candidpixelsbooth.com/a/b/c"
    assert normalize_url("../x", base) == "https://candidpixelsbooth.com/a/x"
    assert normalize_url("./y//z/", base) == "https://candidpixelsbooth.com/a/b/y/z"
    assert normalize_url("/", base) == "https://candidpixelsbooth.com/"
    assert normalize_url("https://candidpixelsbooth.com") == "https://candidpixelsbooth.com/"


def test_offsite_keeps_host_and_case_and_encoding():
    assert normalize_url("HTTP://Example.COM/Path%20x/") == "http://example.com/Path%20x"


def test_probably_html():
    assert not is_probably_html("https://x.com/a.jpg")
    assert not is_probably_html("https://x.com/a.PDF")
    assert is_probably_html("https://x.com/about")
    assert is_probably_html("https://x.com/x.html")
    assert is_probably_html("https://x.com/x.php")


def test_media_host():
    assert is_media_host("images.squarespace-cdn.com")
    assert is_media_host("static.wixstatic.com")
    assert not is_media_host("notsquarespace.com")
    assert host_matches("a.b.com", ("b.com",))


def test_slugify():
    assert slugify_path("https://candidpixelsbooth.com/") == "index"
    assert slugify_path("https://candidpixelsbooth.com/about-us") == "about-us"
    assert slugify_path("https://candidpixelsbooth.com/blog/My Post!") == "blog--my-post"
    assert slugify_path("https://candidpixelsbooth.com/services/photo-booth.html") == "services--photo-booth"
    s = slugify_path("https://candidpixelsbooth.com/p?page=2")
    assert s.startswith("p--q-") and len(s) == len("p--q-") + 8
    assert len(slugify_path("https://candidpixelsbooth.com/" + "a" * 300)) <= 120
    assert slugify_path("https://candidpixelsbooth.com/!!!") == "page"


def test_unique_slug():
    taken = {"a", "a-2"}
    assert unique_slug("b", taken) == "b"
    assert unique_slug("a", taken) == "a-3"
    assert taken == {"a", "a-2"}
