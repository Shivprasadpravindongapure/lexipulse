# LexiPulse — Web Article Scraper & NLP Readability Analytics

[![CI](https://github.com/Shivprasadpravindongapure/lexipulse/actions/workflows/ci.yml/badge.svg)](https://github.com/Shivprasadpravindongapure/lexipulse/actions/workflows/ci.yml)
[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://lexipulse-rw922i6a54rt89gyahigq8.streamlit.app/)

**Live Demo:** https://lexipulse-rw922i6a54rt89gyahigq8.streamlit.app/

![LexiPulse Live Dashboard](assets/dashboard_preview.png)

**LexiPulse** is a modular Python NLP & web-analytics engine with both a **CLI** and an interactive **Streamlit + Plotly dashboard**. It discovers articles from any public RSS/Atom feed, XML sitemap, or URL list, extracts clean article text (stripping HTML boilerplate), computes sentiment and readability metrics, and exports structured Excel/CSV reports.

---

## Architecture

```mermaid
flowchart LR
    A["URLs / RSS / XML Sitemap"] --> B["Crawler & Extractor (trafilatura + BS4 + SSRF Guard)"]
    B --> C["NLP Engine (NLTK VADER + Opinion Lexicon + Gunning Fog)"]
    C --> D["Batch Report (.xlsx / .csv)"]
    C --> E["Streamlit + Plotly Live Dashboard"]
```

## Key Features
- **Multi-Source Discovery:** Supports direct URLs, RSS/Atom feeds, and XML sitemaps (`sitemapindex` & `urlset`).
- **Clean HTML Extraction:** Uses `trafilatura` with `BeautifulSoup` fallback, concurrent fetching (`requests.Session` + `ThreadPoolExecutor`), and SSRF protection blocking private/local IPs.
- **13 NLP & Readability Metrics:**
  - **Sentiment:** VADER Compound Score (`[-1, +1]`), Positive Score, Negative Score, Polarity Score, Subjectivity Score (`[0, +1]`).
  - **Readability:** Average Sentence Length, Percentage of Complex Words, Gunning Fog Index.
  - **Linguistics:** Cleaned Word Count, Complex Word Count, Syllables per Word (vowel-group & silent-suffix rules), Personal Pronouns (excluding `"US"`), Average Word Length.
- **Interactive Live UI + CLI:** Run headless via CLI or visually via Streamlit with live progress tracking, Plotly charts, an Article Inspector tab, and one-click `.xlsx`/`.csv` downloads.

---

## Project Structure

```text
lexipulse/
├── .github/workflows/ci.yml   # GitHub Actions pytest CI
├── app.py                     # Interactive Streamlit + Plotly dashboard
├── streamlit_app.py           # Streamlit Community Cloud entrypoint
├── requirements.txt           # Python dependencies
├── README.md
├── src/
│   └── lexipulse/
│       ├── __init__.py
│       ├── crawler.py         # RSS/Atom/Sitemap URL discovery
│       ├── extractor.py       # SSRF guard, trafilatura & BS4 extraction
│       ├── analyzer.py        # VADER, lexicon sentiment, Gunning Fog & syllable metrics
│       ├── pipeline.py        # Concurrent batch orchestration & Excel/CSV export
│       └── cli.py             # CLI entrypoint
└── tests/
    └── test_lexipulse.py      # Pytest unit tests
```

---

## Quick Start

### 1. Setup Environment
```bash
git clone https://github.com/Shivprasadpravindongapure/lexipulse.git
cd lexipulse
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Launch the Interactive Web UI
```bash
streamlit run streamlit_app.py
```

### 3. Run via CLI
Analyze an RSS feed or sitemap:
```bash
PYTHONPATH=src python -m lexipulse.cli --feed https://blog.python.org/feeds/posts/default?alt=rss --limit 10 --output report.xlsx
```

Analyze specific article URLs:
```bash
PYTHONPATH=src python -m lexipulse.cli --urls https://blog.python.org/ --output report.xlsx
```

### 4. Run Unit Tests
```bash
pytest -v
```
