"""Unit tests for LexiPulse crawler, extractor, SSRF guard, and NLP analyzer."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from lexipulse.analyzer import analyze_text, count_syllables
from lexipulse.crawler import parse_xml_urls
from lexipulse.extractor import extract_article_text, is_safe_public_url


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


def test_ssrf_guard_blocks_private_and_invalid_urls():
    assert is_safe_public_url("http://127.0.0.1/admin")[0] is False
    assert is_safe_public_url("http://localhost:8000")[0] is False
    assert is_safe_public_url("http://169.254.169.254/latest/meta-data/")[0] is False
    assert is_safe_public_url("file:///etc/passwd")[0] is False
    assert is_safe_public_url("https://example.com/article")[0] is True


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


def test_syllable_counter_vowel_groups():
    assert count_syllables("cat") == 1
    assert count_syllables("read") == 1
    assert count_syllables("ended") == 1
    assert count_syllables("boxes") == 1
    assert count_syllables("intelligence") >= 3


def test_analyze_text_vader_pronouns_and_empty_guard():
    empty = analyze_text("")
    assert empty.word_count == 0
    assert empty.fog_index == 0.0
    assert empty.vader_compound == 0.0

    sample = "I know we can improve my code. The US market helps us and ours."
    metrics = analyze_text(sample)
    assert metrics.vader_compound > 0.0
    assert metrics.personal_pronouns == 5  # I, we, my, us, ours (excludes 'US')
