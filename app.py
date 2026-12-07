"""Streamlit interactive dashboard for LexiPulse."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from lexipulse.analyzer import analyze_text
from lexipulse.crawler import discover_urls_from_feed_or_sitemap
from lexipulse.extractor import create_http_session
from lexipulse.pipeline import run_pipeline

st.set_page_config(page_title="LexiPulse | Web & NLP Analytics", page_icon="📊", layout="wide")

st.title("📊 LexiPulse — Web Article & NLP Readability Analytics")
st.caption("Extract clean article text from any public URL, RSS feed, or XML sitemap and analyze sentiment & readability.")

with st.sidebar:
    st.header("Input Source")
    mode = st.radio("Choose mode", ["Article URLs", "RSS / XML Sitemap", "Raw Text"])
    max_articles = st.slider("Max articles (for Feed/Sitemap)", 5, 50, 10)

df_result: pd.DataFrame | None = None

if mode == "Article URLs":
    urls_text = st.text_area(
        "Paste one URL per line",
        value="https://blog.python.org/\nhttps://docs.python.org/3/whatsnew/3.13.html",
        height=120,
    )
    if st.button("Analyze URLs", type="primary"):
        urls = [u.strip() for u in urls_text.splitlines() if u.strip()]
        if urls:
            with st.spinner(f"Scraping and analyzing {len(urls)} URL(s)..."):
                df_result = run_pipeline(urls)
        else:
            st.warning("Please enter at least one valid URL.")

elif mode == "RSS / XML Sitemap":
    feed_url = st.text_input(
        "Enter RSS, Atom, or XML Sitemap URL",
        value="https://blog.python.org/feeds/posts/default?alt=rss",
    )
    if st.button("Crawl & Analyze Feed", type="primary"):
        if feed_url.strip():
            with st.spinner("Discovering URLs and running NLP pipeline..."):
                with create_http_session() as sess:
                    urls = discover_urls_from_feed_or_sitemap(feed_url.strip(), sess, limit=max_articles)
                if urls:
                    df_result = run_pipeline(urls)
                else:
                    st.error("No article URLs discovered from that feed/sitemap.")

else:
    raw_text = st.text_area(
        "Paste any article or paragraph text",
        value=(
            "Artificial intelligence is transforming modern software engineering. "
            "Teams can build reliable, fast, and scalable analytics pipelines with Python."
        ),
        height=160,
    )
    if st.button("Analyze Text", type="primary"):
        metrics = analyze_text(raw_text)
        df_result = pd.DataFrame([{"id": 1, "url": "direct-input", "title": "Direct Text", "status": "ok", **metrics.to_dict()}])

if df_result is not None and not df_result.empty:
    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Articles Analyzed", len(df_result))
    c2.metric("Avg Polarity", f"{df_result['polarity_score'].mean():.3f}")
    c3.metric("Avg Fog Index", f"{df_result['fog_index'].mean():.2f}")
    c4.metric("Avg Word Count", f"{df_result['word_count'].mean():.0f}")

    if len(df_result) > 1:
        col_left, col_right = st.columns(2)
        with col_left:
            fig_scatter = px.scatter(
                df_result,
                x="polarity_score",
                y="subjectivity_score",
                size="word_count",
                hover_data=["title", "url"],
                title="Sentiment Polarity vs Subjectivity",
            )
            st.plotly_chart(fig_scatter, use_container_width=True)
        with col_right:
            fig_fog = px.bar(
                df_result,
                x="id",
                y="fog_index",
                hover_data=["title", "avg_sentence_length"],
                title="Readability (Gunning Fog Index) by Article",
            )
            st.plotly_chart(fig_fog, use_container_width=True)

    st.subheader("Detailed Metrics")
    st.dataframe(df_result, use_container_width=True)

    excel_buf = io.BytesIO()
    df_result.to_excel(excel_buf, index=False)
    st.download_button(
        label="Download Excel Report (.xlsx)",
        data=excel_buf.getvalue(),
        file_name="lexipulse_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
