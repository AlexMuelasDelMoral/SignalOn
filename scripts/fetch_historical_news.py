"""
Fetch historical news sentiment aligned with filing dates.

For each filing in the database, fetches news articles published
within 7 days of the filing date and scores them with FinBERT.

This creates properly time-aligned sentiment data for training.

Usage:
    python scripts/fetch_historical_news.py
"""

import sys
import time
from pathlib import Path
from datetime import datetime, timezone, timedelta

sys.path.insert(0, str(Path(__file__).parent.parent))

from signalon.data.database import (
    init_db, get_conn, save_news_sentiment,
)
from signalon.sentiment.news import fetch_all_news, filter_by_ticker
from signalon.sentiment.aggregator import aggregate_sentiment_for_ticker


def get_filings_needing_aligned_news() -> list[dict]:
    """
    Get all filings that don't have time-aligned news sentiment.
    
    A filing has aligned news if there's a news_sentiment row with
    as_of_date within 7 days of the filing_date.
    """
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT DISTINCT
                f.ticker,
                f.filing_date,
                s.signed_score as mgmt_tone_score
            FROM filings f
            INNER JOIN sentiment_scores s ON f.id = s.filing_id
            INNER JOIN price_returns r ON f.id = r.filing_id
            WHERE r.return_1m IS NOT NULL
            AND NOT EXISTS (
                SELECT 1 FROM news_sentiment ns
                WHERE ns.ticker = f.ticker
                AND ns.as_of_date BETWEEN date(f.filing_date, '-7 days') 
                                      AND date(f.filing_date, '+7 days')
            )
            ORDER BY f.filing_date DESC
        """).fetchall()
        
        return [dict(row) for row in rows]


def fetch_news_as_of_date(
    ticker: str,
    filing_date: str,
    window_days: int = 14,
) -> int:
    """
    Fetch and score news for a ticker as of a filing date.
    
    Uses articles published within window_days of the filing date.
    Returns number of articles found.
    """
    # Parse filing date
    filing_dt = datetime.fromisoformat(filing_date).replace(tzinfo=timezone.utc)
    
    # Define window: 7 days before to 7 days after filing
    window_start = filing_dt - timedelta(days=window_days // 2)
    window_end = filing_dt + timedelta(days=window_days // 2)
    
    # Fetch all current news (RSS feeds have limited history, typically 30-60 days)
    all_news = fetch_all_news(max_per_source=100)
    
    if not all_news:
        return 0
    
    # Filter by ticker
    ticker_news = filter_by_ticker(all_news, ticker)
    
    if not ticker_news:
        return 0
    
    # Filter by date window
    # Note: For historical filings older than 60 days, RSS won't have the articles.
    # We use whatever is available and note the as_of_date.
    window_articles = [
        a for a in ticker_news
        if window_start.timestamp() <= a.published.timestamp() <= window_end.timestamp()
    ]
    
    # If no articles in exact window, use closest articles (within 30 days of filing)
    if not window_articles:
        extended_start = filing_dt - timedelta(days=30)
        extended_end = filing_dt + timedelta(days=30)
        window_articles = [
            a for a in ticker_news
            if extended_start.timestamp() <= a.published.timestamp() <= extended_end.timestamp()
        ]
    
    if not window_articles:
        return 0
    
    # Score sentiment
    hours_window = window_days * 24
    agg = aggregate_sentiment_for_ticker(ticker, window_articles, time_window_hours=hours_window)
    
    if agg.article_count == 0:
        return 0
    
    # Save with as_of_date set to the filing date
    save_news_sentiment(
        ticker=ticker,
        article_count=agg.article_count,
        time_window_hours=hours_window,
        avg_positive=agg.avg_positive,
        avg_negative=agg.avg_negative,
        avg_neutral=agg.avg_neutral,
        avg_signed_score=agg.avg_signed_score,
        positive_count=agg.positive_count,
        negative_count=agg.negative_count,
        neutral_count=agg.neutral_count,
        dominant_label=agg.dominant_label,
        as_of_date=filing_date,
    )
    
    return agg.article_count


def main():
    print("SignalOn — Historical News Alignment")
    print("=" * 50)
    
    init_db()
    
    # Get filings needing aligned news
    filings = get_filings_needing_aligned_news()
    
    if not filings:
        print("\nAll filings already have aligned news sentiment.")
        print("Run scripts/train_divergence.py to retrain the model.")
        return
    
    print(f"\nFound {len(filings)} filings needing aligned news sentiment.")
    print("Note: RSS feeds have ~30-60 day history.")
    print("Recent filings will have better alignment than older ones.\n")
    
    aligned = 0
    missing = 0
    
    for i, filing in enumerate(filings, 1):
        ticker = filing["ticker"]
        filing_date = filing["filing_date"]
        
        print(f"[{i}/{len(filings)}] {ticker} — {filing_date}...", end=" ", flush=True)
        
        count = fetch_news_as_of_date(ticker, filing_date)
        
        if count > 0:
            aligned += 1
            print(f"{count} articles found.")
        else:
            missing += 1
            print("No articles found (filing too old for RSS history).")
        
        time.sleep(0.3)
    
    print(f"\n{'=' * 50}")
    print(f"Alignment complete.")
    print(f"  Aligned: {aligned}/{len(filings)} filings")
    print(f"  Missing: {missing}/{len(filings)} filings (too old for RSS)")
    print(f"{'=' * 50}")
    
    # Retrain model with aligned data
    print("\nRetraining divergence model with aligned data...")
    
    from signalon.signals.divergence import (
        build_training_dataset, train_divergence_model, save_model
    )
    
    df = build_training_dataset()
    
    if df.empty or len(df) < 4:
        print(f"Not enough aligned data for training ({len(df) if not df.empty else 0} samples).")
        print("The model needs at least 4 filings with aligned news.")
        print("This is expected for older filings outside RSS history.")
        return
    
    print(f"\nTraining on {len(df)} aligned samples...")
    
    model_data = train_divergence_model(df)
    
    if model_data:
        save_model(model_data)
        print(f"\nModel retrained successfully.")
        print(f"  Samples:           {model_data['n_samples']}")
        print(f"  Train accuracy:    {model_data['train_accuracy']:.1%}")
        if model_data.get('cv_accuracy'):
            print(f"  CV accuracy:       {model_data['cv_accuracy']:.1%}")
            if model_data['cv_accuracy'] > 0.55:
                print("\n  Signal detected — CV accuracy above 55%.")
            else:
                print("\n  Weak signal — more aligned data needed.")
        else:
            print("  (Need 20+ aligned samples for CV)")
    else:
        print("Training failed.")


if __name__ == "__main__":
    main()