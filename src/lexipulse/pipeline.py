"""Batch orchestration pipeline for scraping and analyzing web articles."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable, Sequence

import pandas as pd

from .analyzer import analyze_text, load_lexicons
from .extractor import ArticleContent, create_http_session, fetch_article

ProgressCallback = Callable[[int, int, str], None]


def run_pipeline(
    urls: Sequence[str],
    output_path: Path | None = None,
    max_workers: int = 8,
    progress_callback: ProgressCallback | None = None,
    include_text: bool = False,
) -> pd.DataFrame:
    """Fetch `urls` concurrently, run NLP analysis, and optionally export to Excel/CSV."""
    stop_words, pos_words, neg_words, sia = load_lexicons()
    session = create_http_session()
    fetched: dict[str, ArticleContent] = {}
    total = len(urls)

    try:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_map = {pool.submit(fetch_article, u, session): u for u in urls}
            done = 0
            for fut in as_completed(future_map):
                res = fut.result()
                fetched[res.url] = res
                done += 1
                if progress_callback is not None:
                    progress_callback(done, total, res.url)
    finally:
        session.close()

    rows: list[dict] = []
    for idx, url in enumerate(urls, start=1):
        art = fetched[url]
        metrics = analyze_text(art.full_text, stop_words, pos_words, neg_words, sia)
        row = {
            "id": idx,
            "url": url,
            "title": art.title,
            "status": "ok" if art.ok else art.error,
            **metrics.to_dict(),
        }
        if include_text:
            row["extracted_text"] = art.full_text
        rows.append(row)

    df = pd.DataFrame(rows)
    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        export_df = df.drop(columns=["extracted_text"], errors="ignore")
        if output_path.suffix.lower() == ".csv":
            export_df.to_csv(output_path, index=False)
        else:
            export_df.to_excel(output_path, index=False)
    return df
