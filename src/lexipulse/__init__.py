"""LexiPulse: Web Article Scraper & NLP Readability/Sentiment Analytics Engine."""

from .analyzer import TextMetrics, analyze_text, ensure_nltk_data
from .crawler import discover_urls_from_feed_or_sitemap
from .extractor import ArticleContent, extract_article_text, fetch_article
from .pipeline import run_pipeline

__all__ = [
    "ArticleContent",
    "TextMetrics",
    "analyze_text",
    "discover_urls_from_feed_or_sitemap",
    "ensure_nltk_data",
    "extract_article_text",
    "fetch_article",
    "run_pipeline",
]
