"""CLI: python -m scraper [options]"""
import argparse
import logging
import sys
from pathlib import Path
from urllib.parse import urlsplit

from .config import DEFAULT_DELAY, DEFAULT_MAX_PAGES, START_URL
from .crawl import crawl
from .fetch import Fetcher
from .urls import is_site_host


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m scraper",
                                description="Scrape candidpixelsbooth.com text and media into a content snapshot.")
    p.add_argument("--out", default="content", help="output directory (default: content)")
    p.add_argument("--start-url", default=START_URL)
    p.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES)
    p.add_argument("--delay", type=float, default=DEFAULT_DELAY,
                   help="seconds between requests to the site (min 0.5)")
    p.add_argument("--no-media", action="store_true", help="do not download media")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)
    if args.delay < 0.5:
        p.error("--delay must be >= 0.5")
    if not is_site_host(urlsplit(args.start_url).hostname or ""):
        p.error("--start-url must be on candidpixelsbooth.com")
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        stream=sys.stderr, format="%(levelname)s %(message)s")
    fetcher = Fetcher(args.delay)
    try:
        site = crawl(Path(args.out), start_url=args.start_url, max_pages=args.max_pages,
                     download_media=not args.no_media, fetcher=fetcher)
    except KeyboardInterrupt:
        print("interrupted; partial output written", file=sys.stderr)
        return 130
    pages = len(site["pages"])
    print(f"pages saved: {pages}, media files: {site['media_count']}, "
          f"media MB: {site['media_bytes'] / 1048576:.1f}, errors: {len(site['errors'])}, "
          f"truncated: {site['truncated']}")
    return 0 if pages >= 1 else 1


if __name__ == "__main__":
    sys.exit(main())
