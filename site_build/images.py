"""Responsive image derivative + favicon generation with Pillow."""
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from PIL import Image, ImageOps

JPEG_QUALITY = 78


@dataclass(frozen=True)
class Variant:
    path: Path
    width: int
    height: int
    fmt: str


def _load(src: Path, max_w: int, crop):
    """Open, transpose, crop. Returns (image, true_width) where true_width is the
    full-resolution width (the image itself may be draft-decoded smaller)."""
    im = Image.open(src)
    orient = im.getexif().get(274, 1)
    swapped = orient in (5, 6, 7, 8)
    true_w = im.height if swapped else im.width
    icc = im.info.get("icc_profile")
    if im.format == "JPEG" and not crop:
        # Decode at reduced size for very large JPEGs; stays >= max_w wide.
        im.draft("RGB", (1, max_w) if swapped else (max_w, 1))
    im = ImageOps.exif_transpose(im)
    if crop:
        im = im.crop(crop)
        true_w = crop[2] - crop[0]
    im.load()
    return im, true_w, icc


def _prep(im: Image.Image, fmt: str) -> Image.Image:
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    if fmt == "jpg":
        if has_alpha:
            rgba = im.convert("RGBA")
            bg = Image.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.getchannel("A"))
            return bg
        return im.convert("RGB")
    return im.convert("RGBA" if has_alpha else "RGB")


def _save(im: Image.Image, path: Path, fmt: str, icc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    out = _prep(im, fmt)
    if fmt == "jpg":
        kw = {"quality": JPEG_QUALITY, "optimize": True, "progressive": True}
        if icc:
            kw["icc_profile"] = icc
        out.save(path, "JPEG", **kw)
    elif fmt == "webp":
        out.save(path, "WEBP", quality=75, method=6)
    elif fmt == "png":
        out.save(path, "PNG", optimize=True)
    else:
        raise ValueError(f"unsupported format: {fmt}")


def make_derivatives(src: Path, out_dir: Path, name: str, widths: Sequence[int],
                     formats: Sequence[str], *, crop=None, force: bool = False) -> list[Variant]:
    src = Path(src)
    out_dir = Path(out_dir)
    if not src.exists():
        raise FileNotFoundError(f"source image not found: {src.name}")
    src_mtime = src.stat().st_mtime
    base = None
    icc = None
    src_w = 0
    variants: list[Variant] = []
    for w in sorted(set(widths)):
        for fmt in formats:
            if base is None:
                base, src_w, icc = _load(src, max(widths), crop)
            tw = min(w, src_w)
            path = out_dir / f"{name}-{tw}.{fmt}"
            if any(v.path == path for v in variants):
                continue
            if (not force) and path.exists() and path.stat().st_mtime >= src_mtime:
                with Image.open(path) as ex:
                    variants.append(Variant(path, ex.width, ex.height, fmt))
                continue
            th = max(1, round(base.height * tw / base.width))
            resized = base.resize((tw, th), Image.LANCZOS) if base.width != tw else base.copy()
            _save(resized, path, fmt, icc)
            variants.append(Variant(path, tw, th, fmt))
    return variants


def make_favicons(src: Path, site_dir: Path, *, force: bool = False) -> list[Path]:
    src = Path(src)
    site_dir = Path(site_dir)
    if not src.exists():
        raise FileNotFoundError(f"source image not found: {src.name}")
    ico = site_dir / "favicon.ico"
    img_dir = site_dir / "assets" / "img"
    touch = img_dir / "apple-touch-icon.png"
    i32 = img_dir / "icon-32.png"
    outs = [ico, touch, i32]
    mt = src.stat().st_mtime
    if not force and all(p.exists() and p.stat().st_mtime >= mt for p in outs):
        return outs
    img_dir.mkdir(parents=True, exist_ok=True)
    im = ImageOps.exif_transpose(Image.open(src)).convert("RGBA")
    side = min(im.size)

    def sized(n: int) -> Image.Image:
        n = min(n, side)
        return im.resize((n, n), Image.LANCZOS)

    sized(180).save(touch, "PNG", optimize=True)
    sized(32).save(i32, "PNG", optimize=True)
    sizes = sorted({min(s, side) for s in (16, 32, 48)})
    sized(max(sizes)).save(ico, format="ICO", sizes=[(s, s) for s in sizes])
    return outs
