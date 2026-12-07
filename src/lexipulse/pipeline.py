"""Batch orchestration pipeline for scraping and analyzing web articles."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Sequence

import pandas as pd

from .analyzer import analyze_text, load_lexicons
from .extractor import ArticleContent, create_http_session, fetch_article


def run_pipeline(
    urls: Sequence[str],
    output_path: Path | None = None,
    max_workers: int = 8,
) -> pd.DataFrame:
    """Fetch `urls` concurrently, run NLP analysis, and optionally export to Excel/CSV."""
    stop_words, pos_words, neg_words = load_lexicons()
    session = create_http_session()
    fetched: dict[str, ArticleContent] = {}

    try:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_map = {pool.submit(fetch_article, u, session): u for u in urls}
            for fut in as_completed(future_map):
                res = fut.result()
                fetched[res.url] = res
    finally:
        session.close()

    rows: list[dict] = []
    for idx, url in enumerate(urls, start=1):
        art = fetched[url]
        metrics = analyze_text(art.full_text, stop_words, pos_words, neg_words)
        rows.append(
            {
                "id": idx,
                "url": url,
                "title": art.title,
                "status": "ok" if art.ok else art.error,
                **metrics.to_dict(),
            }
        )

    df = pd.DataFrame(rows)
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if output_path.suffix.lower() == ".csv":
            df.to_csv(output_path, index=False)
        else:
            df.to_excel(output_path, index=False)
    return df
