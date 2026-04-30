"""
SignalOn — Streamlit entry point.

Run with:
    streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from signalon_pkg.ui.theme import PALETTE, apply_theme, signal_card

st.set_page_config(
    page_title="SignalOn",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

def main():
    with st.sidebar:
        st.markdown("## SignalOn")
        st.markdown(
            f"<p style='color: {PALETTE['text_muted']}; "
            f"font-size: 0.7rem; margin-top: 0.25rem; "
            f"text-transform: uppercase; letter-spacing: 0.12em; "
            f"font-weight: 600;'>Three signals. One view.</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<hr style='border-top: 2px solid {PALETTE['violet_500']}; "
            f"width: 40px; margin: 1rem 0 1.5rem 0;'>",
            unsafe_allow_html=True,
        )

        page = st.radio(
            "Navigate",
            options=[
                "Home",
                "Ticker explorer",
                "Filing analyzer",
                "Live sentiment",
                "Market pulse",
                "Divergence signals",
                "Backtest view",
                "Methodology",
            ],
            label_visibility="collapsed",
        )

        # Data status
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(
            f"<hr style='border-top: 1px solid {PALETTE['border_soft']}; margin: 0.5rem 0;'>",
            unsafe_allow_html=True,
        )
        
        from signalon_pkg.data.database import init_db, get_conn
        
        init_db()

        with get_conn() as conn:
            filing_count = conn.execute("SELECT COUNT(DISTINCT ticker) FROM filings").fetchone()[0]
            sentiment_count = conn.execute("SELECT COUNT(*) FROM sentiment_scores").fetchone()[0]
            news_count = conn.execute("SELECT COUNT(DISTINCT ticker) FROM news_sentiment").fetchone()[0]
        
        st.markdown(
            f"<p style='font-size:10px;color:{PALETTE['text_muted']};font-weight:700;"
            f"letter-spacing:0.1em;text-transform:uppercase;margin:0 0 6px;'>Data coverage</p>"
            f"<p style='font-size:11px;color:{PALETTE['text_secondary']};margin:2px 0;'>"
            f"{filing_count} tickers with filings</p>"
            f"<p style='font-size:11px;color:{PALETTE['text_secondary']};margin:2px 0;'>"
            f"{sentiment_count} filings analyzed</p>"
            f"<p style='font-size:11px;color:{PALETTE['text_secondary']};margin:2px 0;'>"
            f"{news_count} tickers with news</p>",
            unsafe_allow_html=True,
        )

    if page == "Home":
        render_home()
    elif page == "Ticker explorer":
        render_ticker_explorer()
    elif page == "Filing analyzer":
        render_filing_analyzer()
    elif page == "Live sentiment":
        render_live_sentiment()
    elif page == "Market pulse":
        render_market_pulse()
    elif page == "Divergence signals":
        render_divergence_signals()
    elif page == "Backtest view":
        render_backtest()
    elif page == "Methodology":
        render_methodology()


def render_home():
    st.markdown("# SignalOn")
    st.markdown(
        '<p class="tagline">Three signals. One view. '
        'Catch the moments they <em>disagree</em>.</p>',
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3, gap="medium")
    with col1:
        signal_card(
            "01",
            "What management said",
            "Earnings call transcripts run through FinBERT. "
            "Tone scores, hedging detection, theme extraction.",
        )
    with col2:
        signal_card(
            "02",
            "What the crowd thinks",
            "Live news sentiment, scored continuously. "
            "Rolling trends, spike alerts, divergence flags.",
        )
    with col3:
        signal_card(
            "03",
            "What the price did",
            "Actual returns at 1d, 1w, 1m, 3m post-event. "
            "The validation layer that grounds every signal.",
        )

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("---")

    st.markdown("### Why divergence matters")
    st.markdown(
        f"""
        <p style="color: {PALETTE['text_secondary']}; line-height: 1.75;
                  font-size: 1.0625rem; max-width: 720px; font-weight: 400;">
        Most sentiment tools score one source in isolation.
        SignalOn triangulates three independent signals and flags the
        moments they disagree. Historically, those disagreements precede
        outsized moves: management hedges while the crowd cheers, or
        management is confident while the crowd panics. Either way,
        somebody is wrong — and that's the trade.
        </p>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.info("Use the sidebar to start exploring. The Filing Analyzer has a working demo.")


def render_ticker_explorer():
    st.markdown("# Ticker explorer")
    st.markdown(
        f'<p style="color: {PALETTE["text_muted"]}; '
        f'margin-top: -0.5rem; font-size: 1.0625rem;">'
        f'All three signals in one view.</p>',
        unsafe_allow_html=True,
    )
    
    from signalon_pkg.data.database import (
        init_db, get_conn, get_recent_news_sentiment,
    )
    from signalon_pkg.signals.divergence import (
        classify_divergence, calculate_divergence_magnitude,
        predict_divergence_direction,
    )
    
    init_db()
    
    st.markdown("---")
    
    ticker = st.text_input("Enter ticker", value="AAPL", max_chars=8).upper().strip()
    
    if not ticker:
        st.info("Enter a ticker to get started.")
        return
    
    # Fetch all data for this ticker
    with get_conn() as conn:
        # Most recent filing + sentiment
        filing_row = conn.execute("""
            SELECT 
                f.filing_date, f.form_type,
                s.label, s.confidence, s.signed_score,
                s.positive, s.negative, s.neutral
            FROM filings f
            INNER JOIN sentiment_scores s ON f.id = s.filing_id
            WHERE f.ticker = ?
            ORDER BY f.filing_date DESC
            LIMIT 1
        """, (ticker,)).fetchone()
        
        # Most recent returns
        returns_row = conn.execute("""
            SELECT r.return_1d, r.return_1w, r.return_1m, r.return_3m, r.return_6m,
                   r.reference_date
            FROM price_returns r
            INNER JOIN filings f ON r.filing_id = f.id
            WHERE f.ticker = ?
            ORDER BY f.filing_date DESC
            LIMIT 1
        """, (ticker,)).fetchone()
    
    # News sentiment
    news = get_recent_news_sentiment(ticker, hours=720)
    
    has_filing = filing_row is not None
    has_news = news is not None
    has_returns = returns_row is not None
    
    if not has_filing and not has_news:
        st.warning(f"No data for {ticker}. Analyze filings in the Filing Analyzer "
                   f"and fetch news in Live Sentiment first.")
        return
    
    # Signal 1: Management tone
    st.markdown("### Signal 01 — What management said")
    
    if has_filing:
        tone_color = {
            "positive": PALETTE["sage_500"],
            "negative": PALETTE["rose_500"],
            "neutral": PALETTE["text_muted"],
        }[filing_row["label"]]
        
        st.markdown(
            f'<div style="background:white;padding:1.25rem 1.5rem;border-radius:4px;'
            f'border:0.5px solid {PALETTE["border_soft"]};border-left:3px solid {tone_color};'
            f'margin-bottom:1rem;">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;">'
            f'<div>'
            f'<p style="font-size:10px;color:{PALETTE["text_muted"]};font-weight:700;'
            f'letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;">'
            f'{filing_row["form_type"]} · Filed {filing_row["filing_date"]}</p>'
            f'<p style="font-family:Fraunces,serif;font-size:28px;font-weight:700;'
            f'color:{tone_color};margin:0;letter-spacing:-0.02em;text-transform:lowercase;">'
            f'{filing_row["label"]}</p></div>'
            f'<div style="text-align:right;">'
            f'<p style="font-size:10px;color:{PALETTE["text_muted"]};font-weight:700;'
            f'letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;">Signed score</p>'
            f'<p style="font-family:Fraunces,serif;font-size:28px;font-weight:700;'
            f'color:{PALETTE["text_primary"]};margin:0;">{filing_row["signed_score"]:+.2f}</p>'
            f'</div></div></div>',
            unsafe_allow_html=True,
        )
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Positive", f"{filing_row['positive']:.1%}")
        with col2:
            st.metric("Neutral", f"{filing_row['neutral']:.1%}")
        with col3:
            st.metric("Negative", f"{filing_row['negative']:.1%}")
    else:
        st.info(f"No filing data for {ticker}. Analyze a filing in the Filing Analyzer.")
    
    # Signal 2: News sentiment
    st.markdown("---")
    st.markdown("### Signal 02 — What the crowd thinks")
    
    if has_news:
        news_color = {
            "positive": PALETTE["sage_500"],
            "negative": PALETTE["rose_500"],
            "neutral": PALETTE["text_muted"],
        }[news.dominant_label]
        
        st.markdown(
            f'<div style="background:white;padding:1.25rem 1.5rem;border-radius:4px;'
            f'border:0.5px solid {PALETTE["border_soft"]};border-left:3px solid {news_color};'
            f'margin-bottom:1rem;">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;">'
            f'<div>'
            f'<p style="font-size:10px;color:{PALETTE["text_muted"]};font-weight:700;'
            f'letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;">'
            f'{news.article_count} articles analyzed</p>'
            f'<p style="font-family:Fraunces,serif;font-size:28px;font-weight:700;'
            f'color:{news_color};margin:0;letter-spacing:-0.02em;text-transform:lowercase;">'
            f'{news.dominant_label}</p></div>'
            f'<div style="text-align:right;">'
            f'<p style="font-size:10px;color:{PALETTE["text_muted"]};font-weight:700;'
            f'letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;">Signed score</p>'
            f'<p style="font-family:Fraunces,serif;font-size:28px;font-weight:700;'
            f'color:{PALETTE["text_primary"]};margin:0;">{news.avg_signed_score:+.2f}</p>'
            f'</div></div></div>',
            unsafe_allow_html=True,
        )
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Positive", f"{news.avg_positive:.1%}")
        with col2:
            st.metric("Neutral", f"{news.avg_neutral:.1%}")
        with col3:
            st.metric("Negative", f"{news.avg_negative:.1%}")
    else:
        st.info(f"No news data for {ticker}. Fetch news in Live Sentiment.")
    
    # Signal 3: Price returns
    st.markdown("---")
    st.markdown("### Signal 03 — What the price did")
    
    if has_returns:
        st.caption(f"Returns from filing date: {returns_row['reference_date']}")
        
        col1, col2, col3, col4, col5 = st.columns(5)
        
        def fmt(val):
            if val is None:
                return "—"
            return f"{val:+.1f}%"
        
        with col1:
            st.metric("1 day", fmt(returns_row["return_1d"]))
        with col2:
            st.metric("1 week", fmt(returns_row["return_1w"]))
        with col3:
            st.metric("1 month", fmt(returns_row["return_1m"]))
        with col4:
            st.metric("3 months", fmt(returns_row["return_3m"]))
        with col5:
            st.metric("6 months", fmt(returns_row["return_6m"]))
    else:
        st.info(f"No return data for {ticker}.")
    
    # Divergence analysis
    if has_filing and has_news:
        st.markdown("---")
        st.markdown("### Divergence analysis")
        
        mgmt_score = filing_row["signed_score"]
        news_score = news.avg_signed_score
        
        div_type = classify_divergence(mgmt_score, news_score)
        div_magnitude = calculate_divergence_magnitude(mgmt_score, news_score)
        
        type_labels = {
            "mgmt_bullish_crowd_bearish": "Mgmt bullish, crowd bearish",
            "mgmt_bearish_crowd_bullish": "Mgmt bearish, crowd bullish",
            "aligned_bullish": "Both bullish",
            "aligned_bearish": "Both bearish",
            "neutral": "No strong signal",
        }
        
        is_divergent = div_type in ("mgmt_bullish_crowd_bearish", "mgmt_bearish_crowd_bullish")
        div_color = PALETTE["amber_500"] if is_divergent else PALETTE["text_muted"]
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Divergence type", type_labels[div_type])
        with col2:
            st.metric("Gap magnitude", f"{div_magnitude:.2f}")
        with col3:
            if is_divergent:
                st.metric("Status", "DIVERGENCE DETECTED")
            else:
                st.metric("Status", "Aligned")
        
        # Model prediction
        prediction = predict_divergence_direction(mgmt_score, news_score)
        
        if prediction:
            pred_direction, pred_confidence = prediction
            pred_arrow = "▲" if pred_direction == "up" else "▼"
            pred_color = PALETTE["sage_500"] if pred_direction == "up" else PALETTE["rose_500"]
            
            st.markdown(
                f'<div style="background:{PALETTE["violet_50"]};padding:1rem 1.25rem;'
                f'border-radius:4px;margin-top:1rem;display:flex;align-items:center;'
                f'justify-content:space-between;">'
                f'<div>'
                f'<p style="font-size:10px;color:{PALETTE["violet_700"]};font-weight:700;'
                f'letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;">'
                f'Model prediction</p>'
                f'<p style="font-family:Fraunces,serif;font-size:24px;font-weight:700;'
                f'color:{pred_color};margin:0;">{pred_arrow} {pred_direction.upper()}</p></div>'
                f'<div style="text-align:right;">'
                f'<p style="font-size:10px;color:{PALETTE["violet_700"]};font-weight:700;'
                f'letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;">'
                f'Confidence</p>'
                f'<p style="font-family:Fraunces,serif;font-size:24px;font-weight:700;'
                f'color:{PALETTE["violet_700"]};margin:0;">{pred_confidence:.0%}</p>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
        
        if is_divergent:
            st.markdown(
                f'<div style="background:#FAEEDA;padding:0.75rem 1rem;border-radius:4px;'
                f'margin-top:0.75rem;font-size:13px;color:{PALETTE["amber_500"]};'
                f'font-weight:500;">Somebody is wrong — management and the market disagree. '
                f'Historically, these divergences precede outsized moves.</div>',
                unsafe_allow_html=True,
            )


def render_filing_analyzer():
    st.markdown("# Filing analyzer")
    st.markdown(
        f'<p style="color: {PALETTE["text_muted"]}; '
        f'margin-top: -0.5rem; font-size: 1.0625rem;">'
        f'Pull SEC filings and score management tone.</p>',
        unsafe_allow_html=True,
    )

    from signalon_pkg.data.database import init_db
    init_db()

    ticker = st.text_input("Enter ticker", value="AAPL", max_chars=8).upper().strip()

    if not ticker:
        st.info("Enter a ticker to get started.")
        return

    if st.button("Fetch recent filings", type="primary"):
        with st.spinner(f"Fetching filings for {ticker} from SEC EDGAR..."):
            from signalon_pkg.data.edgar import get_recent_filings
            from signalon_pkg.data.database import save_filing
            
            filings = get_recent_filings(ticker, forms=("10-Q", "10-K"), limit=5)
            
            if not filings:
                st.error(f"No filings found for {ticker}. Check the ticker symbol.")
                return
            
            for f in filings:
                save_filing(
                    ticker=f.ticker,
                    form_type=f.form,
                    filing_date=f.filing_date,
                    accession=f.accession,
                    url=f.url,
                )
            
            st.success(f"Found {len(filings)} recent filings for {ticker}.")
            st.session_state["current_ticker"] = ticker
            st.session_state["show_filings"] = True

    if st.session_state.get("show_filings") and st.session_state.get("current_ticker") == ticker:
        st.markdown("---")
        st.markdown("### Recent filings")
        
        from signalon_pkg.data.database import get_recent_filings_for_ticker
        cached = get_recent_filings_for_ticker(ticker, limit=5)
        
        if not cached:
            st.warning("No cached filings. Click 'Fetch recent filings' first.")
            return
        
        for filing in cached:
            with st.expander(f"{filing.form_type} filed {filing.filing_date}"):
                st.caption(f"Accession: {filing.accession}")
                st.caption(f"[View on SEC EDGAR]({filing.url})")
                
                if st.button(f"Analyze this filing", key=filing.accession):
                    analyze_filing(filing)


def analyze_filing(filing):
    """Analyze a filing with FinBERT and fetch price returns."""
    from signalon_pkg.data.database import (
        get_sentiment_for_filing, save_sentiment,
        get_returns_for_filing, save_returns,
    )
    from signalon_pkg.data.edgar import fetch_and_extract_mda
    from signalon_pkg.data.returns import get_returns
    from signalon_pkg.nlp.finbert import score_long_document
    
    cached_sentiment = get_sentiment_for_filing(filing.id)
    
    if cached_sentiment:
        st.success("Using cached sentiment analysis.")
        result_label = cached_sentiment.label
        result_confidence = cached_sentiment.confidence
        result_pos = cached_sentiment.positive
        result_neg = cached_sentiment.negative
        result_neu = cached_sentiment.neutral
        result_signed = cached_sentiment.signed_score
    else:
        with st.spinner("Downloading filing and extracting MD&A section..."):
            mda_text = fetch_and_extract_mda(filing)
        
        if not mda_text:
            st.error("Could not extract MD&A section from this filing.")
            return
        
        st.info(f"Extracted {len(mda_text):,} characters. Running FinBERT...")
        
        with st.spinner("Scoring sentiment (this may take 30-60 seconds)..."):
            result = score_long_document(mda_text)
        
        save_sentiment(
            filing_id=filing.id,
            ticker=filing.ticker,
            label=result.label,
            confidence=result.confidence,
            positive=result.positive,
            negative=result.negative,
            neutral=result.neutral,
            signed_score=result.signed_score,
        )
        
        result_label = result.label
        result_confidence = result.confidence
        result_pos = result.positive
        result_neg = result.negative
        result_neu = result.neutral
        result_signed = result.signed_score
    
    cached_returns = get_returns_for_filing(filing.id)
    
    if cached_returns:
        st.success("Using cached price returns.")
        returns_data = cached_returns
    else:
        with st.spinner("Fetching price returns from filing date..."):
            returns_snapshot = get_returns(filing.ticker, filing.filing_date)
        
        save_returns(
            filing_id=filing.id,
            ticker=filing.ticker,
            reference_date=filing.filing_date,
            return_1d=returns_snapshot.horizons.get("1d"),
            return_1w=returns_snapshot.horizons.get("1w"),
            return_1m=returns_snapshot.horizons.get("1m"),
            return_3m=returns_snapshot.horizons.get("3m"),
            return_6m=returns_snapshot.horizons.get("6m"),
        )
        returns_data = get_returns_for_filing(filing.id)
    
    tone_color = {
        "positive": PALETTE["sage_500"],
        "negative": PALETTE["rose_500"],
        "neutral": PALETTE["text_muted"],
    }[result_label]
    
    st.markdown(
        f'<div style="background: white; padding: 1.75rem 2rem; border-radius: 4px; '
        f'border: 1px solid {PALETTE["border_soft"]}; border-left: 4px solid {tone_color}; '
        f'margin: 1.5rem 0;"><p style="color: {PALETTE["text_muted"]}; font-size: 0.7rem; '
        f'text-transform: uppercase; letter-spacing: 0.12em; font-weight: 700; margin: 0 0 0.5rem;">'
        f'Management tone</p><p style="font-family: \'Fraunces\', serif; font-size: 2.5rem; '
        f'font-weight: 900; color: {tone_color}; margin: 0; letter-spacing: -0.02em; '
        f'text-transform: lowercase;">{result_label}</p>'
        f'<p style="color: {PALETTE["text_secondary"]}; font-size: 0.875rem; '
        f'margin: 0.375rem 0 0; font-weight: 500;">Confidence: {result_confidence:.0%}</p></div>',
        unsafe_allow_html=True,
    )
    
    st.markdown("### Sentiment breakdown")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Positive", f"{result_pos:.1%}")
    with col2:
        st.metric("Neutral", f"{result_neu:.1%}")
    with col3:
        st.metric("Negative", f"{result_neg:.1%}")
    with col4:
        st.metric("Signed score", f"{result_signed:+.2f}")
    
    st.markdown("---")
    st.markdown("### What the price did")
    st.caption(f"Returns measured from filing date: {filing.filing_date}")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    def format_return(val):
        if val is None:
            return "—"
        return f"{val:+.1f}%"
    
    with col1:
        st.metric("1 day", format_return(returns_data.return_1d))
    with col2:
        st.metric("1 week", format_return(returns_data.return_1w))
    with col3:
        st.metric("1 month", format_return(returns_data.return_1m))
    with col4:
        st.metric("3 months", format_return(returns_data.return_3m))
    with col5:
        st.metric("6 months", format_return(returns_data.return_6m))


def render_live_sentiment():
    st.markdown("# Live sentiment")
    st.markdown(
        f'<p style="color: {PALETTE["text_muted"]}; '
        f'margin-top: -0.5rem; font-size: 1.0625rem;">'
        f'Real-time news sentiment per ticker.</p>',
        unsafe_allow_html=True,
    )
    
    from signalon_pkg.data.database import init_db, get_recent_news_sentiment, save_news_sentiment
    from signalon_pkg.sentiment.news import get_news_for_ticker
    from signalon_pkg.sentiment.aggregator import aggregate_sentiment_for_ticker
    
    init_db()
    
    st.markdown("---")
    
    ticker = st.text_input("Enter ticker to analyze news sentiment", value="AAPL", max_chars=8).upper().strip()
    
    col1, col2 = st.columns([3, 1])
    with col1:
        hours_back = st.slider("Time window (hours)", min_value=24, max_value=720, value=168, step=24)
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        fetch_button = st.button("Fetch news sentiment", type="primary")
    
    if not ticker:
        st.info("Enter a ticker to get started.")
        return
    
    cached = get_recent_news_sentiment(ticker, hours=1)
    
    if cached and not fetch_button:
        st.success(f"Using cached sentiment from {cached.fetched_at} UTC")
        display_sentiment_results(cached, ticker, hours_back)
        return
    
    if fetch_button:
        with st.spinner(f"Fetching news for {ticker} from the last {hours_back} hours..."):
            articles = get_news_for_ticker(ticker, hours_back=hours_back)
        
        if not articles:
            st.warning(f"No news articles found for {ticker} in the last {hours_back} hours.")
            return
        
        st.info(f"Found {len(articles)} articles mentioning {ticker}. Scoring with FinBERT...")
        
        with st.spinner("Analyzing sentiment (this may take 15-30 seconds)..."):
            agg = aggregate_sentiment_for_ticker(ticker, articles, time_window_hours=hours_back)
        
        from signalon_pkg.sentiment.market_impact import analyze_impact
        from signalon_pkg.data.database import save_news_impact
        
        impact_count = 0
        for article in articles:
            impacts = analyze_impact(article.title, article.summary or "")
            for impact in impacts:
                save_news_impact(
                    article_title=article.title,
                    article_link=article.link,
                    asset_name=impact.asset_name,
                    asset_class=impact.asset_class,
                    direction=impact.direction,
                    confidence=impact.confidence,
                )
                impact_count += 1
        
        if impact_count > 0:
            st.success(f"Detected {impact_count} cross-asset impacts (view in Market Pulse)")
        
        save_news_sentiment(
            ticker=ticker,
            article_count=agg.article_count,
            time_window_hours=agg.time_window_hours,
            avg_positive=agg.avg_positive,
            avg_negative=agg.avg_negative,
            avg_neutral=agg.avg_neutral,
            avg_signed_score=agg.avg_signed_score,
            positive_count=agg.positive_count,
            negative_count=agg.negative_count,
            neutral_count=agg.neutral_count,
            dominant_label=agg.dominant_label,
        )
        
        display_sentiment_results_from_agg(agg, ticker, hours_back, articles)


def display_sentiment_results(cached, ticker: str, hours: int):
    """Display cached sentiment results."""
    st.markdown("---")
    st.markdown(f"### News sentiment for {ticker}")
    st.caption(f"Based on {cached.article_count} articles from the last {hours} hours")
    
    tone_color = {
        "positive": PALETTE["sage_500"],
        "negative": PALETTE["rose_500"],
        "neutral": PALETTE["text_muted"],
    }[cached.dominant_label]
    
    st.markdown(
        f'<div style="background: white; padding: 1.75rem 2rem; border-radius: 4px; '
        f'border: 1px solid {PALETTE["border_soft"]}; border-left: 4px solid {tone_color}; '
        f'margin: 1rem 0;"><p style="color: {PALETTE["text_muted"]}; font-size: 0.7rem; '
        f'text-transform: uppercase; letter-spacing: 0.12em; font-weight: 700; margin: 0 0 0.5rem;">'
        f'Dominant news tone</p><p style="font-family: \'Fraunces\', serif; font-size: 2.5rem; '
        f'font-weight: 900; color: {tone_color}; margin: 0; letter-spacing: -0.02em; '
        f'text-transform: lowercase;">{cached.dominant_label}</p>'
        f'<p style="color: {PALETTE["text_secondary"]}; font-size: 0.875rem; '
        f'margin: 0.375rem 0 0; font-weight: 500;">{cached.article_count} articles analyzed</p></div>',
        unsafe_allow_html=True,
    )
    
    st.markdown("### Sentiment breakdown")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Positive", f"{cached.avg_positive:.1%}")
    with col2:
        st.metric("Neutral", f"{cached.avg_neutral:.1%}")
    with col3:
        st.metric("Negative", f"{cached.avg_negative:.1%}")
    with col4:
        st.metric("Signed score", f"{cached.avg_signed_score:+.2f}")
    
    st.markdown("---")
    st.markdown("### Article distribution")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Positive articles", cached.positive_count)
    with col2:
        st.metric("Neutral articles", cached.neutral_count)
    with col3:
        st.metric("Negative articles", cached.negative_count)
    
    is_spike = abs(cached.avg_signed_score) > 0.3
    if is_spike:
        st.markdown("---")
        direction = "bullish" if cached.avg_signed_score > 0 else "bearish"
        st.warning(f"**Sentiment spike detected**: News tone is unusually {direction} for {ticker}.")


def display_sentiment_results_from_agg(agg, ticker: str, hours: int, articles):
    """Display fresh sentiment results from aggregator."""
    st.markdown("---")
    st.markdown(f"### News sentiment for {ticker}")
    st.caption(f"Based on {agg.article_count} articles from the last {hours} hours")
    
    tone_color = {
        "positive": PALETTE["sage_500"],
        "negative": PALETTE["rose_500"],
        "neutral": PALETTE["text_muted"],
    }[agg.dominant_label]
    
    st.markdown(
        f'<div style="background: white; padding: 1.75rem 2rem; border-radius: 4px; '
        f'border: 1px solid {PALETTE["border_soft"]}; border-left: 4px solid {tone_color}; '
        f'margin: 1rem 0;"><p style="color: {PALETTE["text_muted"]}; font-size: 0.7rem; '
        f'text-transform: uppercase; letter-spacing: 0.12em; font-weight: 700; margin: 0 0 0.5rem;">'
        f'Dominant news tone</p><p style="font-family: \'Fraunces\', serif; font-size: 2.5rem; '
        f'font-weight: 900; color: {tone_color}; margin: 0; letter-spacing: -0.02em; '
        f'text-transform: lowercase;">{agg.dominant_label}</p>'
        f'<p style="color: {PALETTE["text_secondary"]}; font-size: 0.875rem; '
        f'margin: 0.375rem 0 0; font-weight: 500;">Strength: {agg.sentiment_strength}</p></div>',
        unsafe_allow_html=True,
    )
    
    st.markdown("### Sentiment breakdown")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Positive", f"{agg.avg_positive:.1%}")
    with col2:
        st.metric("Neutral", f"{agg.avg_neutral:.1%}")
    with col3:
        st.metric("Negative", f"{agg.avg_negative:.1%}")
    with col4:
        st.metric("Signed score", f"{agg.avg_signed_score:+.2f}")
    
    st.markdown("---")
    st.markdown("### Article distribution")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Positive articles", agg.positive_count)
    with col2:
        st.metric("Neutral articles", agg.neutral_count)
    with col3:
        st.metric("Negative articles", agg.negative_count)
    
    from signalon_pkg.sentiment.aggregator import detect_sentiment_spike
    is_spike = detect_sentiment_spike(agg, baseline_avg_score=0.0, spike_threshold=0.3)
    
    if is_spike:
        st.markdown("---")
        direction = "bullish" if agg.avg_signed_score > 0 else "bearish"
        st.warning(f"**Sentiment spike detected**: News tone is unusually {direction} for {ticker}.")
    
    st.markdown("---")
    st.markdown("### Recent articles")
    
    sorted_articles = sorted(agg.article_scores, key=lambda x: x[0].published, reverse=True)
    
    for article, score in sorted_articles[:10]:
        with st.expander(f"{article.title} ({article.source})"):
            st.caption(f"Published: {article.published.strftime('%Y-%m-%d %H:%M UTC')}")
            st.caption(f"[Read full article]({article.link})")
            
            sentiment_color = {
                "positive": PALETTE["sage_500"],
                "negative": PALETTE["rose_500"],
                "neutral": PALETTE["text_muted"],
            }[score.label]
            
            st.markdown(
                f"<p style='color: {sentiment_color}; font-weight: 600; margin-top: 0.5rem;'>"
                f"Sentiment: {score.label.upper()} ({score.confidence:.0%})</p>",
                unsafe_allow_html=True
            )
            
            if article.summary:
                st.markdown(f"_{article.summary[:200]}..._")


def render_market_pulse():
    st.markdown("# Market pulse")
    st.markdown(
        f'<p style="color: {PALETTE["text_muted"]}; '
        f'margin-top: -0.5rem; font-size: 1.0625rem;">'
        f'Top financial news and cross-asset impact analysis.</p>',
        unsafe_allow_html=True,
    )
    
    from signalon_pkg.data.database import init_db, get_impacts_grouped_by_article
    
    init_db()
    
    st.markdown("---")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        asset_filter = st.selectbox(
            "Filter by asset class",
            options=["all", "equities", "etfs", "bonds", "commodities", "fx", "other"],
            format_func=lambda x: x.capitalize() if x != "all" else "All assets",
        )
    with col2:
        hours_back = st.selectbox(
            "Time window",
            options=[4, 12, 24, 48, 168, 720],
            index=2,
            format_func=lambda x: f"{x}h" if x < 168 else ("7 days" if x == 168 else "30 days"),
)
    
    fetch_button = st.button("Refresh market pulse", type="primary")
    
    if fetch_button:
        with st.spinner("Fetching latest financial news and analyzing impact..."):
            from signalon_pkg.sentiment.news import fetch_all_news
            from signalon_pkg.sentiment.market_impact import analyze_impact
            from signalon_pkg.data.database import save_news_impact
            
            articles = fetch_all_news(max_per_source=20)
            
            if not articles:
                st.error("Could not fetch news. Please try again.")
                return
            
            saved_count = 0
            for article in articles[:30]:
                impacts = analyze_impact(article.title, article.summary or "")
                if impacts:
                    for impact in impacts:
                        save_news_impact(
                            article_title=article.title,
                            article_link=article.link,
                            asset_name=impact.asset_name,
                            asset_class=impact.asset_class,
                            direction=impact.direction,
                            confidence=impact.confidence,
                        )
                        saved_count += 1
            
            st.success(f"Analyzed {len(articles[:30])} articles with {saved_count} asset impacts detected.")
    
    st.markdown("---")
    
    filter_val = None if asset_filter == "all" else asset_filter
    articles = get_impacts_grouped_by_article(hours=hours_back, asset_class=filter_val)
    
    if not articles:
        st.info("No market-moving news found. Click 'Refresh market pulse' to fetch the latest news.")
        return
    
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    
    recent, today, older = [], [], []
    
    for article in articles:
        created_str = article["created_at"]
        if "+" in created_str or created_str.endswith("Z"):
            created = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
        else:
            created = datetime.fromisoformat(created_str).replace(tzinfo=timezone.utc)
        
        age_hours = (now - created).total_seconds() / 3600
        
        if age_hours < 2:
            recent.append(article)
        elif age_hours < 12:
            today.append(article)
        else:
            older.append(article)
    
    if recent:
        st.markdown("### Breaking now")
        render_impact_cards(recent)
    
    if today:
        st.markdown("### Earlier today" if recent else f"### Last {hours_back} hours")
        render_impact_cards(today)
    
    if older and hours_back > 12:
        st.markdown("### Yesterday")
        render_impact_cards(older[:10])


def render_impact_cards(articles: list[dict]):
    """Render news cards using Streamlit native components."""
    from signalon_pkg.sentiment.market_impact import get_display_name
    from datetime import datetime, timezone
    
    for article in articles:
        bullish_count = sum(1 for i in article["impacts"] if i["direction"] == "bullish")
        bearish_count = sum(1 for i in article["impacts"] if i["direction"] == "bearish")
        
        if bullish_count > bearish_count:
            badge_text = "BULLISH"
            badge_color = PALETTE["sage_500"]
        elif bearish_count > bullish_count:
            badge_text = "BEARISH"
            badge_color = PALETTE["rose_500"]
        else:
            badge_text = "NEUTRAL"
            badge_color = PALETTE["text_muted"]
        
        created_str = article["created_at"]
        if "+" in created_str or created_str.endswith("Z"):
            created = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
        else:
            created = datetime.fromisoformat(created_str).replace(tzinfo=timezone.utc)
        
        now = datetime.now(timezone.utc)
        age_minutes = int((now - created).total_seconds() / 60)
        
        if age_minutes < 60:
            time_ago = f"{age_minutes}m ago"
        elif age_minutes < 1440:
            time_ago = f"{age_minutes // 60}h ago"
        else:
            time_ago = f"{age_minutes // 1440}d ago"
        
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(
                    f"<span style='color:{badge_color};font-weight:700;font-size:11px;letter-spacing:0.08em;'>{badge_text}</span> "
                    f"<span style='color:{PALETTE['text_muted']};font-size:11px;font-weight:600;letter-spacing:0.06em;'>{time_ago}</span>",
                    unsafe_allow_html=True,
                )
            
            st.markdown(
                f"<h4 style='font-family:Fraunces,serif;font-size:17px;font-weight:600;"
                f"line-height:1.4;margin:6px 0 12px;color:{PALETTE['text_primary']};'>"
                f"{article['article_title']}</h4>",
                unsafe_allow_html=True,
            )
            
            seen = set()
            unique_impacts = []
            for impact in article["impacts"]:
                if impact["asset_name"] not in seen:
                    seen.add(impact["asset_name"])
                    unique_impacts.append(impact)
            
            tags_html = ""
            for impact in unique_impacts[:8]:
                if impact["direction"] == "bullish":
                    arrow = "▲"
                    tag_bg = PALETTE["violet_50"]
                    tag_color = PALETTE["violet_700"]
                elif impact["direction"] == "bearish":
                    arrow = "▼"
                    tag_bg = "#FAECE7"
                    tag_color = PALETTE["rose_500"]
                else:
                    arrow = "—"
                    tag_bg = PALETTE["bg_secondary"]
                    tag_color = PALETTE["text_muted"]
                
                name = get_display_name(impact["asset_name"])
                tags_html += f'<span style="display:inline-block;background:{tag_bg};color:{tag_color};font-size:11px;font-weight:600;padding:4px 10px;border-radius:4px;margin:0 6px 6px 0;">{name} {arrow}</span>'
            
            if tags_html:
                st.markdown(f"<div style='margin-bottom:8px;'>{tags_html}</div>", unsafe_allow_html=True)
            
            st.markdown(
                f"<a href='{article['article_link']}' target='_blank' "
                f"style='font-size:11px;color:{PALETTE['violet_500']};text-decoration:none;"
                f"font-weight:600;text-transform:uppercase;letter-spacing:0.08em;'>Read article →</a>",
                unsafe_allow_html=True,
            )


def render_divergence_signals():
    st.markdown("# Divergence signals")
    st.markdown(
        f'<p style="color: {PALETTE["text_muted"]}; '
        f'margin-top: -0.5rem; font-size: 1.0625rem;">'
        f'When management tone and news sentiment disagree.</p>',
        unsafe_allow_html=True,
    )
    
    from signalon_pkg.signals.divergence import get_current_divergences, load_model
    from signalon_pkg.data.database import init_db
    
    init_db()
    model_data = load_model()
    
    st.markdown("---")
    
    if model_data is None:
        with st.container(border=True):
            st.markdown(
                f"<p style='font-size:11px;color:{PALETTE['text_muted']};font-weight:700;"
                f"letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;'>Model status</p>"
                f"<p style='font-family:Fraunces,serif;font-size:18px;font-weight:600;"
                f"color:{PALETTE['text_primary']};margin:0 0 6px;'>No model trained yet</p>"
                f"<p style='font-size:13px;color:{PALETTE['text_secondary']};margin:0;line-height:1.5;'>"
                f"Analyze 10+ filings, fetch news sentiment for those tickers, then run "
                f"<code>python scripts/train_divergence.py</code></p>",
                unsafe_allow_html=True,
            )
    else:
        cv_acc = model_data.get("cv_accuracy")
        cv_text = f"CV accuracy: {cv_acc:.1%}" if cv_acc else "Training only (need 20+ samples for CV)"
        
        with st.container(border=True):
            st.markdown(
                f"<p style='font-size:11px;color:{PALETTE['sage_500']};font-weight:700;"
                f"letter-spacing:0.1em;text-transform:uppercase;margin:0 0 4px;'>Model active</p>"
                f"<p style='font-family:Fraunces,serif;font-size:18px;font-weight:600;"
                f"color:{PALETTE['text_primary']};margin:0 0 6px;'>"
                f"XGBoost classifier · {model_data['n_samples']} samples</p>"
                f"<p style='font-size:13px;color:{PALETTE['text_secondary']};margin:0;'>"
                f"Train accuracy: {model_data['train_accuracy']:.1%} · {cv_text}</p>",
                unsafe_allow_html=True,
            )
    
    signals = get_current_divergences()
    
    if not signals:
        st.info("No divergence data available. Analyze filings and fetch news sentiment to start.")
        return
    
    st.markdown("### Current divergences")
    st.caption(f"{len(signals)} ticker(s) with both filing and news data, sorted by magnitude")
    
    filter_type = st.selectbox(
        "Filter by type",
        options=["all", "mgmt_bullish_crowd_bearish", "mgmt_bearish_crowd_bullish", 
                "aligned_bullish", "aligned_bearish", "neutral"],
        format_func=lambda x: {
            "all": "All signals",
            "mgmt_bullish_crowd_bearish": "Mgmt bullish, crowd bearish",
            "mgmt_bearish_crowd_bullish": "Mgmt bearish, crowd bullish",
            "aligned_bullish": "Both bullish",
            "aligned_bearish": "Both bearish",
            "neutral": "No strong signal",
        }[x],
    )
    
    if filter_type != "all":
        signals = [s for s in signals if s.divergence_type == filter_type]
    
    if not signals:
        st.info(f"No signals matching filter.")
        return
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    for signal in signals:
        render_divergence_card(signal)


def render_divergence_card(signal):
    """Render a divergence signal card using Streamlit native components."""
    
    type_styles = {
        "mgmt_bullish_crowd_bearish": {
            "color": PALETTE["amber_500"],
            "label": "MGMT BULLISH · CROWD BEARISH",
            "description": "Management is confident but the market disagrees",
        },
        "mgmt_bearish_crowd_bullish": {
            "color": PALETTE["amber_500"],
            "label": "MGMT BEARISH · CROWD BULLISH",
            "description": "Management is hedging but the market is enthusiastic",
        },
        "aligned_bullish": {
            "color": PALETTE["sage_500"],
            "label": "ALIGNED BULLISH",
            "description": "Management and crowd both positive",
        },
        "aligned_bearish": {
            "color": PALETTE["rose_500"],
            "label": "ALIGNED BEARISH",
            "description": "Management and crowd both negative",
        },
        "neutral": {
            "color": PALETTE["text_muted"],
            "label": "NEUTRAL",
            "description": "No strong directional signal from either source",
        },
    }
    
    style = type_styles.get(signal.divergence_type, type_styles["neutral"])
    
    with st.container(border=True):
        # Header row: badge + ticker + filing date
        col1, col2 = st.columns([3, 1])
        with col1:
            st.markdown(
                f"<span style='background:{style['color']}22;color:{style['color']};"
                f"font-size:10px;font-weight:700;padding:3px 9px;border-radius:3px;"
                f"letter-spacing:0.08em;'>{style['label']}</span> "
                f"<span style='font-family:Fraunces,serif;font-size:24px;font-weight:700;"
                f"color:{PALETTE['text_primary']};letter-spacing:-0.02em;margin-left:8px;'>"
                f"{signal.ticker}</span>",
                unsafe_allow_html=True,
            )
        with col2:
            st.markdown(
                f"<p style='text-align:right;font-size:11px;color:{PALETTE['text_muted']};"
                f"font-weight:600;letter-spacing:0.06em;text-transform:uppercase;margin-top:8px;'>"
                f"Filed {signal.filing_date}</p>",
                unsafe_allow_html=True,
            )
        
        # Description
        st.markdown(
            f"<p style='font-size:13px;color:{PALETTE['text_secondary']};"
            f"margin:8px 0 14px;line-height:1.5;font-style:italic;'>{style['description']}</p>",
            unsafe_allow_html=True,
        )
        
        # Score row using native columns + metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Mgmt tone", f"{signal.mgmt_tone_score:+.2f}")
        with col2:
            st.metric("News sentiment", f"{signal.news_sentiment_score:+.2f}")
        with col3:
            st.metric("Gap", f"{signal.divergence_magnitude:.2f}")
        
        # Prediction + Actual tags
        tags = []
        if signal.predicted_direction:
            pred_arrow = "▲" if signal.predicted_direction == "up" else "▼"
            pred_color = PALETTE["sage_500"] if signal.predicted_direction == "up" else PALETTE["rose_500"]
            tags.append(
                f"<span style='display:inline-block;background:{PALETTE['violet_50']};"
                f"color:{PALETTE['violet_700']};padding:6px 12px;border-radius:4px;"
                f"font-size:12px;font-weight:600;letter-spacing:0.04em;margin-right:8px;'>"
                f"MODEL: <span style='color:{pred_color};'>{pred_arrow} {signal.predicted_direction.upper()}</span> "
                f"({signal.prediction_confidence:.0%})</span>"
            )
        
        if signal.actual_return_1m is not None:
            actual_arrow = "▲" if signal.actual_return_1m > 0 else "▼"
            actual_color = PALETTE["sage_500"] if signal.actual_return_1m > 0 else PALETTE["rose_500"]
            tags.append(
                f"<span style='display:inline-block;background:white;border:0.5px solid {PALETTE['border_soft']};"
                f"padding:6px 12px;border-radius:4px;font-size:12px;font-weight:600;letter-spacing:0.04em;'>"
                f"ACTUAL 1M: <span style='color:{actual_color};'>{actual_arrow} {signal.actual_return_1m:+.1f}%</span></span>"
            )
        
        if tags:
            st.markdown(f"<div style='margin-top:12px;'>{''.join(tags)}</div>", unsafe_allow_html=True)


def render_backtest():
    st.markdown("# Backtest view")
    st.markdown(
        f'<p style="color: {PALETTE["text_muted"]}; '
        f'margin-top: -0.5rem; font-size: 1.0625rem;">'
        f'All analyzed filings with sentiment and actual returns.</p>',
        unsafe_allow_html=True,
    )
    
    from signalon_pkg.data.database import init_db, get_all_analyzed_filings
    init_db()
    
    filings = get_all_analyzed_filings()
    
    if not filings:
        st.info("No filings analyzed yet. Go to Filing Analyzer to get started.")
        return
    
    st.markdown(f"**{len(filings)} filings analyzed**")
    st.markdown("---")
    
    import pandas as pd
    df = pd.DataFrame(filings)
    
    display_df = df[[
        "ticker", "form_type", "filing_date", "label", 
        "signed_score", "return_1d", "return_1w", "return_1m", "return_3m"
    ]].copy()
    
    display_df.columns = ["Ticker", "Form", "Date", "Tone", "Score", "1d", "1w", "1m", "3m"]
    
    for col in ["1d", "1w", "1m", "3m"]:
        display_df[col] = display_df[col].apply(
            lambda x: f"{x:+.1f}%" if pd.notna(x) else "—"
        )
    
    display_df["Score"] = display_df["Score"].apply(lambda x: f"{x:+.2f}")
    
    st.dataframe(display_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    st.markdown("### Summary statistics")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        positive_count = sum(1 for f in filings if f["label"] == "positive")
        st.metric("Positive filings", positive_count)
    with col2:
        negative_count = sum(1 for f in filings if f["label"] == "negative")
        st.metric("Negative filings", negative_count)
    with col3:
        neutral_count = sum(1 for f in filings if f["label"] == "neutral")
        st.metric("Neutral filings", neutral_count)
    
    st.markdown("---")
    st.markdown("### Direction accuracy")
    st.caption("Did positive tone predict positive 1-month returns?")
    
    correct_1m = 0
    total_1m = 0
    for f in filings:
        if f["return_1m"] is not None:
            total_1m += 1
            predicted = 1 if f["signed_score"] > 0 else -1
            actual = 1 if f["return_1m"] > 0 else -1
            if predicted == actual:
                correct_1m += 1
    
    if total_1m > 0:
        accuracy = (correct_1m / total_1m) * 100
        st.metric("1-month direction accuracy", f"{accuracy:.1f}%", 
                  help=f"{correct_1m} correct out of {total_1m} filings")
    else:
        st.info("Not enough data yet for accuracy calculation.")


def render_methodology():
    st.markdown("# Methodology")
    st.markdown(
        f"""
        <p style="color: {PALETTE['text_secondary']}; line-height: 1.75;
                  font-size: 1.0625rem; max-width: 720px;">
        Every signal in SignalOn is computed transparently from public data,
        with its data quality tagged honestly: real (live API data),
        curated (manually verified), or estimated (interpolated).
        </p>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Data sources")
    st.markdown("""
- **Earnings call transcripts**: SEC EDGAR (free, public). 8-K, 10-Q, 10-K filings.
- **Crowd sentiment**: Financial news RSS from 22 sources including Yahoo Finance, Investing.com, Bloomberg, FT, WSJ, CNBC, MarketWatch, Reuters, AP, Nasdaq.
- **Price data**: yfinance (Yahoo Finance backend).
    """)

    st.markdown("### Models")
    st.markdown("""
- **Management tone**: [FinBERT](https://huggingface.co/ProsusAI/finbert) — a BERT model fine-tuned on financial communications.
- **News sentiment**: FinBERT applied to news headlines and summaries, aggregated per ticker.
- **Divergence detector**: XGBoost classifier trained on (management tone, news sentiment) → forward return direction.
    """)

    st.markdown("### Limitations")
    st.markdown("""
- SEC filings are not full earnings call transcripts.
- News sentiment relies on RSS feeds with potential delays.
- Divergence model is statistical, not causal.
    """)

    st.markdown("### Divergence signal — methodology note")
    st.markdown("""
The divergence detector compares management tone from the most recent SEC filing
against current news sentiment. This measures whether the market has revised its
view since management last spoke publicly.

**Known limitation**: True temporal alignment (news sentiment from the same week
as the filing) requires a paid historical news API. The current implementation
uses the most recent available news sentiment as a proxy for market opinion.
This is documented transparently and represents a known area for improvement.
""")

if __name__ == "__main__":
    main()