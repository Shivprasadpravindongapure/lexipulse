"""URL discovery from XML sitemaps and RSS/Atom feeds."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Iterable

import requests


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def parse_xml_urls(xml_text: str) -> tuple[list[str], list[str]]:
    """Return (nested_sitemap_urls, page_or_feed_urls) from a sitemap or RSS/Atom XML."""
    root = ET.fromstring(xml_text)
    root_name = _local_name(root.tag)

    if root_name == "sitemapindex":
        sitemaps = [
            el.text.strip()
            for el in root.iter()
            if _local_name(el.tag) == "loc" and el.text and el.text.strip()
        ]
        return sitemaps, []

    if root_name == "urlset":
        urls = [
            el.text.strip()
            for el in root.iter()
            if _local_name(el.tag) == "loc" and el.text and el.text.strip()
        ]
        return [], urls

    if root_name in {"rss", "rdf"}:
        urls = [
            el.text.strip()
            for el in root.findall(".//item/link")
            if el.text and el.text.strip()
        ]
        return [], urls

    if root_name == "feed":
        urls: list[str] = []
        for entry in root.iter():
            if _local_name(entry.tag) == "entry":
                for child in entry:
                    if _local_name(child.tag) == "link":
                        href = child.attrib.get("href") or (child.text or "").strip()
                        if href:
                            urls.append(href.strip())
                            break
        return [], urls

    return [], []


def discover_urls_from_feed_or_sitemap(
    source_url: str,
    session: requests.Session,
    limit: int = 50,
    timeout: int = 20,
) -> list[str]:
    """Discover up to `limit` unique article URLs from a sitemap or RSS/Atom URL."""
    resp = session.get(source_url, timeout=timeout)
    resp.raise_for_status()

    nested_sitemaps, direct_urls = parse_xml_urls(resp.text)
    collected: list[str] = []
    seen: set[str] = set()

    def _add_urls(candidates: Iterable[str]) -> None:
        for url in candidates:
            if url not in seen:
                seen.add(url)
                collected.append(url)
                if len(collected) >= limit:
                    break

    _add_urls(direct_urls)
    for sm_url in nested_sitemaps:
        if len(collected) >= limit:
            break
        sm_resp = session.get(sm_url, timeout=timeout)
        sm_resp.raise_for_status()
        _, sm_urls = parse_xml_urls(sm_resp.text)
        _add_urls(sm_urls)

    return collected
