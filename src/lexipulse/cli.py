"""Command-line interface for LexiPulse."""

from __future__ import annotations

import argparse
from pathlib import Path

from .crawler import discover_urls_from_feed_or_sitemap
from .extractor import create_http_session
from .pipeline import run_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="lexipulse",
        description="Scrape web articles and compute NLP sentiment & readability metrics.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--urls", nargs="+", help="One or more article URLs to analyze")
    group.add_argument("--feed", help="RSS, Atom, or XML Sitemap URL to discover articles from")
    parser.add_argument("--limit", type=int, default=20, help="Max URLs to crawl from --feed")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("lexipulse_report.xlsx"),
        help="Output .xlsx or .csv file path",
    )
    args = parser.parse_args()

    if args.feed:
        with create_http_session() as sess:
            urls = discover_urls_from_feed_or_sitemap(args.feed, sess, limit=args.limit)
    else:
        urls = args.urls

    df = run_pipeline(urls, output_path=args.output)
    print(f"Analyzed {len(df)} articles -> {args.output}")


if __name__ == "__main__":
    main()
