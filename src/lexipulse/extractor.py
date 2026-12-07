"""Resilient HTTP fetching and clean HTML article text extraction."""

from __future__ import annotations

from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

NOISE_SELECTORS = (
    "script, style, noscript, iframe, svg, form, nav, header, footer, aside, "
    "figure, .sharedaddy, .yarpp-related, .related-posts, .comments-area"
)


@dataclass(frozen=True)
class ArticleContent:
    """Extracted article title, body text, and fetch status."""

    url: str
    title: str
    body: str
    ok: bool
    error: str = ""

    @property
    def full_text(self) -> str:
        return f"{self.title}\n\n{self.body}".strip()


def create_http_session() -> requests.Session:
    """Create a requests.Session with retry/backoff and browser User-Agent."""
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=0.8,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=16, pool_maxsize=16)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(
        {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
    )
    return session


def extract_article_text(html: str) -> tuple[str, str]:
    """Extract clean article title and body text from an HTML page."""
    soup = BeautifulSoup(html, "lxml")

    title_el = (
        soup.select_one("h1.entry-title")
        or soup.select_one("article h1")
        or soup.find("h1")
        or soup.find("title")
    )
    title = title_el.get_text(" ", strip=True) if title_el else ""

    content_el = (
        soup.select_one("article .entry-content")
        or soup.select_one("div.entry-content")
        or soup.select_one("div.post-content")
        or soup.find("article")
        or soup.find("main")
    )
    if content_el is None:
        return title, ""

    for noisy in content_el.select(NOISE_SELECTORS):
        noisy.decompose()

    blocks = [
        el.get_text(" ", strip=True)
        for el in content_el.find_all(["p", "h2", "h3", "h4", "li"])
        if el.get_text(" ", strip=True)
    ]
    body = "\n".join(blocks) if blocks else content_el.get_text(" ", strip=True)
    return title.strip(), body.strip()


def fetch_article(
    url: str, session: requests.Session | None = None, timeout: int = 20
) -> ArticleContent:
    """Download and extract a single article URL."""
    own_session = session is None
    sess = session or create_http_session()
    try:
        resp = sess.get(url, timeout=timeout)
        if resp.status_code != 200:
            return ArticleContent(url=url, title="", body="", ok=False, error=f"HTTP {resp.status_code}")
        title, body = extract_article_text(resp.text)
        if not (title or body):
            return ArticleContent(url=url, title="", body="", ok=False, error="No readable content found")
        return ArticleContent(url=url, title=title, body=body, ok=True)
    except Exception as exc:
        return ArticleContent(url=url, title="", body="", ok=False, error=str(exc))
    finally:
        if own_session:
            sess.close()
