"""
Background scheduler for SignalOn.

Keeps data fresh automatically by running batch analysis on a schedule.
Runs as a background thread inside the Streamlit app.

Schedule:
- News sentiment: every 6 hours
- Market pulse refresh: every 6 hours  
- Filings check: every 24 hours (filings only drop quarterly, no need to hammer EDGAR)
- Model retrain: every 24 hours
"""

from __future__ import annotations

import threading
import time
import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

# Track when each job last ran (in-memory, resets on app restart)
_last_run: dict[str, datetime] = {}

# Intervals in seconds
INTERVALS = {
    "news": 6 * 3600,       # 6 hours
    "market_pulse": 6 * 3600,
    "filings": 24 * 3600,   # 24 hours
    "model": 24 * 3600,
}

# Default watchlist (keep in sync with batch_analyze.py)
WATCHLIST = [
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA",
    "AMD", "INTC", "NFLX", "CRM", "ADBE", "ORCL",
    "JPM", "BAC", "GS", "MS", "V", "MA",
    "XOM", "CVX",
    "JNJ", "PFE", "LLY",
    "WMT", "HD", "MCD", "NKE", "DIS",
    "BA", "CAT",
]

_scheduler_thread: threading.Thread | None = None
_stop_event = threading.Event()


def _should_run(job_name: str) -> bool:
    """Check if a job is due to run."""
    if job_name not in _last_run:
        return True
    elapsed = (datetime.now(timezone.utc) - _last_run[job_name]).total_seconds()
    return elapsed >= INTERVALS[job_name]


def _mark_ran(job_name: str):
    """Record that a job just ran."""
    _last_run[job_name] = datetime.now(timezone.utc)


def run_news_job():
    """Fetch and score news for all watchlist tickers."""
    from signalon_pkg.sentiment.news import get_news_for_ticker
    from signalon_pkg.sentiment.aggregator import aggregate_sentiment_for_ticker
    from signalon_pkg.sentiment.market_impact import analyze_impact
    from signalon_pkg.data.database import (
        save_news_sentiment, save_news_impact, init_db
    )
    
    init_db()
    logger.info("Scheduler: starting news job")
    
    for ticker in WATCHLIST:
        try:
            articles = get_news_for_ticker(ticker, hours_back=720)  # 30 days
            if not articles:
                continue
            
            agg = aggregate_sentiment_for_ticker(ticker, articles, time_window_hours=720)
            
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
            
            logger.info(f"Scheduler: news done for {ticker}")
            time.sleep(0.5)
        
        except Exception as e:
            logger.error(f"Scheduler: news error for {ticker}: {e}")
    
    _mark_ran("news")
    logger.info("Scheduler: news job complete")


def run_filings_job():
    """Check for new filings for all watchlist tickers."""
    from signalon_pkg.data.edgar import get_recent_filings, fetch_and_extract_mda
    from signalon_pkg.data.database import (
        save_filing, get_filing_by_accession,
        get_sentiment_for_filing, save_sentiment,
        get_returns_for_filing, save_returns, init_db,
    )
    from signalon_pkg.data.returns import get_returns
    from signalon_pkg.nlp.finbert import score_long_document
    
    init_db()
    logger.info("Scheduler: starting filings job")
    
    for ticker in WATCHLIST:
        try:
            filings = get_recent_filings(ticker, forms=("10-Q", "10-K"), limit=2)
            
            for filing in filings:
                save_filing(
                    ticker=filing.ticker,
                    form_type=filing.form,
                    filing_date=filing.filing_date,
                    accession=filing.accession,
                    url=filing.url,
                )
                
                stored = get_filing_by_accession(filing.accession)
                if not stored:
                    continue
                
                if get_sentiment_for_filing(stored.id):
                    continue
                
                mda_text = fetch_and_extract_mda(filing)
                if not mda_text:
                    continue
                
                result = score_long_document(mda_text)
                
                save_sentiment(
                    filing_id=stored.id,
                    ticker=ticker,
                    label=result.label,
                    confidence=result.confidence,
                    positive=result.positive,
                    negative=result.negative,
                    neutral=result.neutral,
                    signed_score=result.signed_score,
                )
                
                if not get_returns_for_filing(stored.id):
                    returns = get_returns(ticker, filing.filing_date)
                    save_returns(
                        filing_id=stored.id,
                        ticker=ticker,
                        reference_date=filing.filing_date,
                        return_1d=returns.horizons.get("1d"),
                        return_1w=returns.horizons.get("1w"),
                        return_1m=returns.horizons.get("1m"),
                        return_3m=returns.horizons.get("3m"),
                        return_6m=returns.horizons.get("6m"),
                    )
                
                logger.info(f"Scheduler: analyzed {ticker} {filing.form} {filing.filing_date}")
                time.sleep(1)
        
        except Exception as e:
            logger.error(f"Scheduler: filings error for {ticker}: {e}")
    
    _mark_ran("filings")
    logger.info("Scheduler: filings job complete")


def run_model_job():
    """Retrain the divergence model."""
    from signalon_pkg.signals.divergence import (
        build_training_dataset, train_divergence_model, save_model
    )
    
    logger.info("Scheduler: retraining model")
    
    try:
        df = build_training_dataset()
        if not df.empty and len(df) >= 4:
            model_data = train_divergence_model(df)
            if model_data:
                save_model(model_data)
                logger.info(f"Scheduler: model retrained with {model_data['n_samples']} samples")
    except Exception as e:
        logger.error(f"Scheduler: model error: {e}")
    
    _mark_ran("model")


def _scheduler_loop():
    """Main scheduler loop. Runs in a background thread."""
    logger.info("Scheduler: background thread started")
    
    while not _stop_event.is_set():
        try:
            if _should_run("news"):
                run_news_job()
            
            if _should_run("filings"):
                run_filings_job()
            
            if _should_run("model"):
                run_model_job()
        
        except Exception as e:
            logger.error(f"Scheduler: loop error: {e}")
        
        # Check every 5 minutes
        _stop_event.wait(timeout=300)
    
    logger.info("Scheduler: background thread stopped")


def start_scheduler():
    """
    Start the background scheduler thread.
    
    Safe to call multiple times — will not start a second thread.
    Designed to be called once from app.py on startup.
    """
    global _scheduler_thread
    
    if _scheduler_thread is not None and _scheduler_thread.is_alive():
        return
    
    _stop_event.clear()
    _scheduler_thread = threading.Thread(
        target=_scheduler_loop,
        daemon=True,
        name="signalon-scheduler",
    )
    _scheduler_thread.start()
    logger.info("Scheduler: started")


def stop_scheduler():
    """Stop the background scheduler thread."""
    _stop_event.set()


def get_scheduler_status() -> dict:
    """Return current scheduler status for display in the UI."""
    is_running = _scheduler_thread is not None and _scheduler_thread.is_alive()
    
    def fmt_last_run(job: str) -> str:
        if job not in _last_run:
            return "Never"
        delta = datetime.now(timezone.utc) - _last_run[job]
        minutes = int(delta.total_seconds() / 60)
        if minutes < 60:
            return f"{minutes}m ago"
        hours = minutes // 60
        return f"{hours}h ago"
    
    def fmt_next_run(job: str) -> str:
        if job not in _last_run:
            return "Next startup"
        elapsed = (datetime.now(timezone.utc) - _last_run[job]).total_seconds()
        remaining = INTERVALS[job] - elapsed
        if remaining <= 0:
            return "Pending"
        hours = int(remaining // 3600)
        minutes = int((remaining % 3600) // 60)
        if hours > 0:
            return f"in {hours}h {minutes}m"
        return f"in {minutes}m"
    
    return {
        "running": is_running,
        "jobs": {
            "news": {
                "last_run": fmt_last_run("news"),
                "next_run": fmt_next_run("news"),
                "interval": "Every 6h",
            },
            "filings": {
                "last_run": fmt_last_run("filings"),
                "next_run": fmt_next_run("filings"),
                "interval": "Every 24h",
            },
            "model": {
                "last_run": fmt_last_run("model"),
                "next_run": fmt_next_run("model"),
                "interval": "Every 24h",
            },
        },
        "watchlist_size": len(WATCHLIST),
    }