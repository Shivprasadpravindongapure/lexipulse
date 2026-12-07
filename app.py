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


@st.cache_data(ttl=3600, show_spinner=False)
def cached_discover(feed_url: str, limit: int) -> list[str]:
    with create_http_session() as sess:
        return discover_urls_from_feed_or_sitemap(feed_url, sess, limit=limit)


def main() -> None:
    st.set_page_config(page_title="LexiPulse | Web & NLP Analytics", page_icon="📊", layout="wide")

    st.title("📊 LexiPulse — Web Article & NLP Readability Analytics")
    st.caption(
        "Extract clean article text from any public URL, RSS feed, or XML sitemap and analyze "
        "VADER/lexicon sentiment & Gunning Fog readability in real time."
    )

    with st.sidebar:
        st.header("Input Source")
        mode = st.radio("Choose mode", ["Article URLs", "RSS / XML Sitemap", "Raw Text"])
        max_articles = st.slider("Max articles (for Feed/Sitemap)", 3, 50, 10)
        st.divider()
        st.markdown(
            "**Features:**\n"
            "- `trafilatura` + BS4 extraction\n"
            "- SSRF public-URL validation\n"
            "- VADER + Lexicon sentiment\n"
            "- Gunning Fog readability"
        )

    if "df_result" not in st.session_state:
        st.session_state.df_result = None

    if mode == "Article URLs":
        urls_text = st.text_area(
            "Paste one public URL per line",
            value="https://blog.python.org/\nhttps://docs.python.org/3/whatsnew/3.13.html",
            height=120,
        )
        if st.button("Analyze URLs", type="primary"):
            urls = [u.strip() for u in urls_text.splitlines() if u.strip()]
            if urls:
                progress_bar = st.progress(0, text="Starting extraction...")
                df_live = run_pipeline(
                    urls,
                    include_text=True,
                    progress_callback=lambda d, t, u: progress_bar.progress(
                        d / t, text=f"Processed {d}/{t}: {u[:60]}"
                    ),
                )
                progress_bar.empty()
                st.session_state.df_result = df_live
            else:
                st.warning("Please enter at least one valid URL.")

    elif mode == "RSS / XML Sitemap":
        feed_url = st.text_input(
            "Enter RSS, Atom, or XML Sitemap URL",
            value="https://blog.python.org/feeds/posts/default?alt=rss",
        )
        if st.button("Crawl & Analyze Feed", type="primary"):
            if feed_url.strip():
                with st.spinner("Discovering article URLs..."):
                    urls = cached_discover(feed_url.strip(), max_articles)
                if urls:
                    progress_bar = st.progress(0, text=f"Found {len(urls)} URLs. Extracting...")
                    df_live = run_pipeline(
                        urls,
                        include_text=True,
                        progress_callback=lambda d, t, u: progress_bar.progress(
                            d / t, text=f"Processed {d}/{t}: {u[:60]}"
                        ),
                    )
                    progress_bar.empty()
                    st.session_state.df_result = df_live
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
            st.session_state.df_result = pd.DataFrame(
                [
                    {
                        "id": 1,
                        "url": "direct-input",
                        "title": "Direct Text",
                        "status": "ok",
                        **metrics.to_dict(),
                        "extracted_text": raw_text,
                    }
                ]
            )

    df_result: pd.DataFrame | None = st.session_state.df_result
    if df_result is not None and not df_result.empty:
        st.divider()
        ok_count = int((df_result["status"] == "ok").sum())
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Succeeded", f"{ok_count}/{len(df_result)}")
        c2.metric("Avg VADER", f"{df_result['vader_compound'].mean():.3f}")
        c3.metric("Avg Polarity", f"{df_result['polarity_score'].mean():.3f}")
        c4.metric("Avg Fog Index", f"{df_result['fog_index'].mean():.2f}")
        c5.metric("Avg Word Count", f"{df_result['word_count'].mean():.0f}")

        tab_charts, tab_table, tab_inspect = st.tabs(
            ["📈 Charts", "📋 Metrics Table", "🔍 Article Inspector"]
        )

        with tab_charts:
            if len(df_result) > 1:
                col_left, col_right = st.columns(2)
                with col_left:
                    fig_scatter = px.scatter(
                        df_result,
                        x="vader_compound",
                        y="subjectivity_score",
                        size=df_result["word_count"].clip(lower=1),
                        color="status",
                        hover_data=["title", "url"],
                        title="VADER Sentiment vs Subjectivity",
                    )
                    st.plotly_chart(fig_scatter, use_container_width=True)
                with col_right:
                    fig_fog = px.bar(
                        df_result,
                        x="id",
                        y="fog_index",
                        color="vader_compound",
                        hover_data=["title", "avg_sentence_length"],
                        title="Readability (Gunning Fog Index) by Article",
                    )
                    st.plotly_chart(fig_fog, use_container_width=True)
            else:
                st.info("Analyze 2 or more articles to view multi-article comparison charts.")

        with tab_table:
            display_df = df_result.drop(columns=["extracted_text"], errors="ignore")
            st.dataframe(display_df, use_container_width=True)

            dl1, dl2 = st.columns(2)
            with dl1:
                excel_buf = io.BytesIO()
                display_df.to_excel(excel_buf, index=False)
                st.download_button(
                    label="Download Excel Report (.xlsx)",
                    data=excel_buf.getvalue(),
                    file_name="lexipulse_report.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            with dl2:
                st.download_button(
                    label="Download CSV Report (.csv)",
                    data=display_df.to_csv(index=False).encode("utf-8"),
                    file_name="lexipulse_report.csv",
                    mime="text/csv",
                )

        with tab_inspect:
            options = [f"#{r['id']} — {r['title'] or r['url']}" for _, r in df_result.iterrows()]
            selected = st.selectbox("Select an article to inspect", options)
            sel_idx = options.index(selected)
            row = df_result.iloc[sel_idx]
            st.markdown(f"**URL:** {row['url']}  |  **Status:** `{row['status']}`")
            st.markdown(
                f"**VADER:** `{row['vader_compound']}` | **Polarity:** `{row['polarity_score']}` | "
                f"**Fog Index:** `{row['fog_index']}` | **Words:** `{row['word_count']}`"
            )
            st.text_area(
                "Extracted Clean Text", value=str(row.get("extracted_text", "")), height=260
            )


if __name__ == "__main__":
    main()
