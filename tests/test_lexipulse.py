"""Unit tests for LexiPulse crawler, extractor, and NLP analyzer."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from lexipulse.analyzer import analyze_text, count_syllables
from lexipulse.crawler import parse_xml_urls
from lexipulse.extractor import extract_article_text


def test_parse_xml_urls_rss_and_sitemap():
    rss = """<?xml version="1.0"?>
    <rss version="2.0"><channel>
      <item><link>https://example.com/post-1</link></item>
      <item><link>https://example.com/post-2</link></item>
    </channel></rss>"""
    nested, urls = parse_xml_urls(rss)
    assert nested == []
    assert urls == ["https://example.com/post-1", "https://example.com/post-2"]

    sitemap = """<?xml version="1.0"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://example.com/a</loc></url>
    </urlset>"""
    nested, urls = parse_xml_urls(sitemap)
    assert nested == []
    assert urls == ["https://example.com/a"]


def test_extract_article_text_removes_boilerplate():
    html = """
    <html><body>
      <nav>Navigation Links</nav>
      <h1 class="entry-title">Clean Engineering</h1>
      <article>
        <div class="entry-content">
          <p>Python makes data pipelines simple.</p>
          <script>console.log('ignore');</script>
          <p>Testing keeps systems reliable.</p>
        </div>
      </article>
      <footer>Site Footer</footer>
    </body></html>
    """
    title, body = extract_article_text(html)
    assert title == "Clean Engineering"
    assert "Python makes data pipelines simple." in body
    assert "Testing keeps systems reliable." in body
    assert "Navigation Links" not in body
    assert "Site Footer" not in body
    assert "console.log" not in body


def test_syllable_counter():
    assert count_syllables("cat") == 1
    assert count_syllables("ended") == 1
    assert count_syllables("boxes") == 1
    assert count_syllables("intelligence") >= 3


def test_analyze_text_pronouns_and_empty_guard():
    empty = analyze_text("", stop_words=set(), pos_words=set(), neg_words=set())
    assert empty.word_count == 0
    assert empty.fog_index == 0.0

    sample = "I know we can improve my code. The US market helps us and ours."
    metrics = analyze_text(
        sample,
        stop_words={"the", "and", "can"},
        pos_words={"improve"},
        neg_words=set(),
    )
    assert metrics.positive_score == 1
    assert metrics.negative_score == 0
    assert metrics.personal_pronouns == 5  # I, we, my, us, ours (excludes 'US')
