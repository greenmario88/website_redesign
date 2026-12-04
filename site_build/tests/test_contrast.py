import re
from pathlib import Path

import pytest

CSS = Path(__file__).resolve().parents[1] / "static" / "css" / "styles.css"


def _vars():
    root = re.search(r":root\s*\{(.*?)\}", CSS.read_text(encoding="utf-8"), re.S).group(1)
    return {m.group(1): m.group(2) for m in re.finditer(r"--(color-[a-z-]+):\s*(#[0-9A-Fa-f]{6})", root)}


def _lum(hexv):
    c = [int(hexv[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("fg,bg", [("ink", "cream"), ("ink", "white"), ("ink-muted", "cream"),
                                   ("blue-dark", "cream"), ("blue-dark", "white"),
                                   ("ink", "gold"), ("white", "ink")])
def test_aa_text(fg, bg):
    v = _vars()
    assert ratio(v[f"color-{fg}"], v[f"color-{bg}"]) >= 4.5


def test_large_accent_on_dark():
    v = _vars()
    assert ratio(v["color-gold"], v["color-ink"]) >= 3.0
