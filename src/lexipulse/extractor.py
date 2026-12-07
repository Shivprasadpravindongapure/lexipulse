"""Resilient HTTP fetching, SSRF protection, and clean HTML article extraction."""

from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse

import requests
import trafilatura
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


def is_safe_public_url(url: str) -> tuple[bool, str]:
    """Validate that `url` uses http(s) and does not resolve to private/internal IPs."""
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False, "Invalid URL syntax"

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False, "URL must use http:// or https://"

    host = parsed.hostname.lower()
    if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
        return False, "Local/internal hosts are not permitted"

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False, "Private or reserved IP addresses are not permitted"
    except ValueError:
        try:
            resolved = socket.gethostbyname(host)
            ip = ipaddress.ip_address(resolved)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
                return False, "Target host resolves to a private IP"
        except OSError:
            pass

    return True, ""


def create_http_session() -> requests.Session:
    """Create a requests.Session with retry/backoff and browser User-Agent."""
    session = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=0.5,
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
    """Extract clean article title and body text using trafilatura with BS4 fallback."""
    soup = BeautifulSoup(html, "lxml")

    title_el = (
        soup.select_one("h1.entry-title")
        or soup.select_one("article h1")
        or soup.find("h1")
        or soup.find("title")
    )
    title = title_el.get_text(" ", strip=True) if title_el else ""

    extracted = trafilatura.extract(
        html,
        include_comments=False,
        include_tables=False,
        favor_precision=True,
    )
    if extracted and len(extracted.strip()) > 80:
        return title.strip(), extracted.strip()

    content_el = (
        soup.select_one("article .entry-content")
        or soup.select_one("div.entry-content")
        or soup.select_one("div.post-content")
        or soup.find("article")
        or soup.find("main")
    )
    if content_el is None:
        return title.strip(), ""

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
    url: str, session: requests.Session | None = None, timeout: int = 12
) -> ArticleContent:
    """Validate, download, and extract a single article URL."""
    safe, reason = is_safe_public_url(url)
    if not safe:
        return ArticleContent(url=url, title="", body="", ok=False, error=reason)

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
