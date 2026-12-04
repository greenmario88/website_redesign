"""CLI: python -m site_build [options]"""
import argparse
import logging
import sys
from pathlib import Path

from .build import build
from .config import CONTENT_DIR, SITE_DIR


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m site_build",
                                description="Build the static site into site/ from the content snapshot.")
    p.add_argument("--out", default=str(SITE_DIR), help="output directory (default: site)")
    p.add_argument("--content", default=str(CONTENT_DIR), help="content snapshot directory (default: content)")
    p.add_argument("--force", action="store_true", help="regenerate all images")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        stream=sys.stderr, format="%(levelname)s %(message)s")
    res = build(Path(args.out), Path(args.content), force=args.force)
    print(f"pages: {len(res['pages'])}, images: {res['images']}, "
          f"image MB: {res['image_bytes'] / 1048576:.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
