from pathlib import Path

import pytest
from PIL import Image

from site_build.images import make_derivatives
from site_build.render import render


def _jpg(path: Path, size=(300, 200), exif_orient=None):
    im = Image.new("RGB", size, (200, 50, 50))
    if exif_orient:
        ex = Image.Exif()
        ex[274] = exif_orient
        im.save(path, "JPEG", exif=ex)
    else:
        im.save(path, "JPEG")
    return path


def test_no_upscaling(tmp_path):
    src = _jpg(tmp_path / "a.jpg")
    vs = make_derivatives(src, tmp_path / "o", "a", (480, 960), ("jpg",))
    assert len(vs) == 1 and vs[0].width == 300 and vs[0].height == 200
    assert vs[0].path.name == "a-300.jpg"


def test_exif_orientation_transposed(tmp_path):
    src = _jpg(tmp_path / "a.jpg", (300, 200), exif_orient=6)
    v = make_derivatives(src, tmp_path / "o", "a", (100,), ("jpg",))[0]
    assert v.height > v.width
    with Image.open(v.path) as im:
        assert im.height > im.width


def test_rgba_png_to_jpg_flattened_and_webp_keeps_alpha(tmp_path):
    src = tmp_path / "a.png"
    Image.new("RGBA", (100, 100), (255, 0, 0, 0)).save(src)
    jpg = make_derivatives(src, tmp_path / "o", "a", (50,), ("jpg",))[0]
    webp = make_derivatives(src, tmp_path / "o", "a", (50,), ("webp",))[0]
    with Image.open(jpg.path) as im:
        assert im.mode == "RGB"
        r, g, b = im.getpixel((10, 10))
        assert min(r, g, b) > 240
    with Image.open(webp.path) as im:
        assert "A" in im.convert("RGBA").getbands()
        assert im.convert("RGBA").getpixel((10, 10))[3] == 0


def test_skip_if_fresh_and_force(tmp_path):
    src = _jpg(tmp_path / "a.jpg")
    v = make_derivatives(src, tmp_path / "o", "a", (100,), ("jpg",))[0]
    import os
    os.utime(v.path, (v.path.stat().st_atime, src.stat().st_mtime + 1000))
    m = v.path.stat().st_mtime
    v2 = make_derivatives(src, tmp_path / "o", "a", (100,), ("jpg",))[0]
    assert v.path.stat().st_mtime == m and v2.width == 100
    make_derivatives(src, tmp_path / "o", "a", (100,), ("jpg",), force=True)
    assert v.path.stat().st_mtime != m


def test_missing_source_raises(tmp_path):
    with pytest.raises(FileNotFoundError, match="nope.jpg"):
        make_derivatives(tmp_path / "nope.jpg", tmp_path / "o", "n", (100,), ("jpg",))


def test_render_unknown_token_raises():
    with pytest.raises(KeyError):
        render("{{nope}}", {}, {})
    with pytest.raises(KeyError):
        render("{{picture:nope}}", {}, {})
