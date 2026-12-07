# LexiPulse — Web Article Scraper & NLP Readability Analytics

**LexiPulse** is a modular Python NLP & web-analytics engine with both a **CLI** and an interactive **Streamlit dashboard**. It discovers articles from any public RSS/Atom feed, XML sitemap, or URL list, extracts clean article text (stripping HTML boilerplate), computes sentiment and readability metrics, and exports structured Excel/CSV reports.

---

## Architecture

```mermaid
flowchart LR
    A["URLs / RSS / XML Sitemap"] --> B["Crawler & Extractor (requests + BeautifulSoup)"]
    B --> C["NLP Engine (NLTK + Readability + Regex)"]
    C --> D["Batch Report (.xlsx / .csv)"]
    C --> E["Streamlit + Plotly Dashboard"]
```

## Key Features
- **Multi-Source Discovery:** Supports direct URLs, RSS/Atom feeds, and XML sitemaps (`sitemapindex` & `urlset`).
- **Clean HTML Extraction:** Concurrent HTTP fetching with exponential retries (`requests.Session` + `ThreadPoolExecutor`) and boilerplate removal (`nav`, `header`, `footer`, `script`, ads).
- **12 NLP & Readability Metrics:**
  - **Sentiment:** Positive Score, Negative Score, Polarity Score (`[-1, +1]`), Subjectivity Score (`[0, +1]`).
  - **Readability:** Average Sentence Length, Percentage of Complex Words, Gunning Fog Index.
  - **Linguistics:** Cleaned Word Count, Complex Word Count, Syllables per Word, Personal Pronouns (excluding `"US"`), Average Word Length.
- **Interactive UI + CLI:** Run headless via CLI or visually via `streamlit run app.py` with Plotly charts and one-click `.xlsx` download.

---

## Project Structure

```text
lexipulse/
├── app.py                     # Interactive Streamlit + Plotly web UI
├── requirements.txt           # Python dependencies
├── README.md
├── src/
│   └── lexipulse/
│       ├── __init__.py
│       ├── crawler.py         # RSS/Atom/Sitemap URL discovery
│       ├── extractor.py       # Resilient HTTP + BeautifulSoup text extraction
│       ├── analyzer.py        # Sentiment, Gunning Fog, syllable & pronoun metrics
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
streamlit run app.py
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
