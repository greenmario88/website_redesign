from scraper.render import page_to_markdown


def test_markdown_exact():
    page = {
        "title": "About \"Us\"", "url": "https://candidpixelsbooth.com/about", "meta_description": None,
        "blocks": [
            {"type": "heading", "level": 2, "text": "Hi"},
            {"type": "paragraph", "text": "Some text."},
            {"type": "list", "ordered": False, "items": ["a", "- b"]},
            {"type": "list", "ordered": True, "items": ["one", "two"]},
            {"type": "blockquote", "text": "Quote"},
            {"type": "image", "url": "https://x/y.jpg", "alt": "Y", "local": "media/y.jpg"},
            {"type": "image", "url": "https://x/z.jpg", "alt": "Z", "local": None},
            {"type": "video", "url": "https://youtu.be/1"},
            {"type": "table", "rows": [["A", "B|C"], ["1", "2"]]},
            {"type": "button", "text": "Go", "url": "https://candidpixelsbooth.com/go"},
            {"type": "button", "text": "Plain", "url": None},
        ],
        "links": [
            {"url": "https://candidpixelsbooth.com/", "text": "Home", "internal": True},
            {"url": "https://candidpixelsbooth.com/", "text": "Dup", "internal": True},
            {"url": "https://candidpixelsbooth.com/x", "text": "", "internal": True},
            {"url": "https://other.com/", "text": "Off", "internal": False},
        ],
        "iframes": [{"url": "https://maps/x", "title": "Map"}, {"url": "https://book/y", "title": ""}],
    }
    expected = """---
title: "About \\"Us\\""
url: "https://candidpixelsbooth.com/about"
description: null
---

## Hi

Some text.

- a
- - b

1. one
2. two

> Quote

![Y](../media/y.jpg)

![Z](https://x/z.jpg)

[Video](https://youtu.be/1)

| A | B\\|C |
| --- | --- |
| 1 | 2 |

[Go](https://candidpixelsbooth.com/go)

Plain

## Links

- [Home](https://candidpixelsbooth.com/)
- [https://candidpixelsbooth.com/x](https://candidpixelsbooth.com/x)

## Embeds

- [Map](https://maps/x)
- [https://book/y](https://book/y)
"""
    assert page_to_markdown(page) == expected
