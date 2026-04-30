# signalon/ui/pages/analyzer.py

import streamlit as st

from signalon_pkg.data.edgar import fetch_latest_10q_text
from signalon_pkg.nlp.finbert import score_long_document


st.header("📄 SEC 10‑Q Sentiment Analyzer")

ticker = st.text_input("Enter ticker (e.g. AAPL)", max_chars=10)

if st.button("Analyze latest 10‑Q") and ticker:
    try:
        with st.spinner("Fetching latest 10‑Q from SEC EDGAR..."):
            filing = fetch_latest_10q_text(ticker)

        with st.spinner("Running FinBERT sentiment analysis..."):
            sentiment = score_long_document(filing["text"])

        st.subheader(f"{filing['ticker']} — 10‑Q")
        st.caption(
            f"Filed {filing['filing_date']} | "
            f"CIK {filing['cik']}"
        )

        st.metric(
            "Overall Sentiment Score",
            f"{sentiment['signed_score']:+.2f}",
            help="Positive minus Negative probability"
        )

        st.write("### Sentiment Breakdown")
        st.write({
            "Positive": sentiment["positive"],
            "Neutral": sentiment["neutral"],
            "Negative": sentiment["negative"],
        })

        with st.expander("Show extracted filing text"):
            st.text(filing["text"][:20_000])

    except Exception as e:
        st.error(str(e))