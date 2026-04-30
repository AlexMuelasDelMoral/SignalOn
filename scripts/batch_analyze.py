"""
Batch analyzer for SignalOn.

Automatically fetches filings, analyzes sentiment, and fetches news
for a predefined list of tickers. Run this once to populate the database,
then let the scheduler keep it fresh.

Usage:
    python scripts/batch_analyze.py
    python scripts/batch_analyze.py --tickers AAPL MSFT NVDA
    python scripts/batch_analyze.py --news-only
    python scripts/batch_analyze.py --filings-only
"""

import sys
import argparse
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from signalon_pkg.data.database import init_db

# Default watchlist — edit this to add/remove tickers
DEFAULT_TICKERS = [
    # Mega cap tech
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA",
    # Other tech
    "AMD", "INTC", "NFLX", "CRM", "ADBE", "ORCL",
    # Financial
    "JPM", "BAC", "GS", "MS", "V", "MA",
    # Energy
    "XOM", "CVX",
    # Healthcare
    "JNJ", "PFE", "LLY",
    # Consumer
    "WMT", "HD", "MCD", "NKE", "DIS",
    # Industrial
    "BA", "CAT",
]


def analyze_filings_for_ticker(ticker: str) -> bool:
    """Fetch and analyze the most recent filing for a ticker."""
    from signalon_pkg.data.edgar import get_recent_filings, fetch_and_extract_mda
    from signalon_pkg.data.database import (
        save_filing, get_recent_filings_for_ticker,
        get_sentiment_for_filing, save_sentiment,
        get_returns_for_filing, save_returns,
    )
    from signalon_pkg.data.returns import get_returns
    from signalon_pkg.nlp.finbert import score_long_document
    
    print(f"  [{ticker}] Fetching filings...")
    
    try:
        filings = get_recent_filings(ticker, forms=("10-Q", "10-K"), limit=3)
        
        if not filings:
            print(f"  [{ticker}] No filings found. Skipping.")
            return False
        
        for filing in filings:
            # Save filing to database
            filing_id = save_filing(
                ticker=filing.ticker,
                form_type=filing.form,
                filing_date=filing.filing_date,
                accession=filing.accession,
                url=filing.url,
            )
            
            # Get the stored filing to access its ID
            from signalon_pkg.data.database import get_filing_by_accession
            stored = get_filing_by_accession(filing.accession)
            if not stored:
                continue
            
            # Skip if already analyzed
            if get_sentiment_for_filing(stored.id):
                print(f"  [{ticker}] {filing.form} {filing.filing_date} — already analyzed, skipping.")
                continue
            
            print(f"  [{ticker}] Analyzing {filing.form} {filing.filing_date}...")
            
            # Extract MD&A and score
            mda_text = fetch_and_extract_mda(filing)
            if not mda_text:
                print(f"  [{ticker}] Could not extract MD&A. Skipping.")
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
            
            print(f"  [{ticker}] Sentiment: {result.label} ({result.signed_score:+.2f})")
            
            # Fetch price returns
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
                print(f"  [{ticker}] Returns fetched.")
            
            # Small delay to be polite to SEC servers
            time.sleep(1)
        
        return True
    
    except Exception as e:
        print(f"  [{ticker}] Error: {e}")
        return False


def fetch_news_for_ticker(ticker: str, days: int = 30) -> bool:
    """Fetch and score news sentiment for a ticker."""
    from signalon_pkg.sentiment.news import get_news_for_ticker
    from signalon_pkg.sentiment.aggregator import aggregate_sentiment_for_ticker
    from signalon_pkg.sentiment.market_impact import analyze_impact
    from signalon_pkg.data.database import save_news_sentiment, save_news_impact
    
    print(f"  [{ticker}] Fetching news ({days} days)...")
    
    try:
        hours_back = days * 24
        articles = get_news_for_ticker(ticker, hours_back=hours_back, max_per_source=50)
        
        if not articles:
            print(f"  [{ticker}] No news found.")
            return False
        
        print(f"  [{ticker}] Found {len(articles)} articles. Scoring...")
        
        agg = aggregate_sentiment_for_ticker(ticker, articles, time_window_hours=hours_back)
        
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
        
        # Save market impacts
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
        
        print(f"  [{ticker}] Sentiment: {agg.dominant_label} "
              f"({agg.avg_signed_score:+.2f}) · {impact_count} impacts saved")
        
        return True
    
    except Exception as e:
        print(f"  [{ticker}] News error: {e}")
        return False


def run_batch(
    tickers: list[str],
    do_filings: bool = True,
    do_news: bool = True,
    news_days: int = 30,
):
    """Run batch analysis for a list of tickers."""
    
    print(f"\nSignalOn Batch Analyzer")
    print(f"{'='*50}")
    print(f"Tickers: {len(tickers)}")
    print(f"Filings: {'yes' if do_filings else 'no'}")
    print(f"News: {'yes (' + str(news_days) + ' days)' if do_news else 'no'}")
    print(f"{'='*50}\n")
    
    init_db()
    
    filing_success = 0
    news_success = 0
    
    for i, ticker in enumerate(tickers, 1):
        print(f"\n[{i}/{len(tickers)}] Processing {ticker}...")
        
        if do_filings:
            if analyze_filings_for_ticker(ticker):
                filing_success += 1
        
        if do_news:
            if fetch_news_for_ticker(ticker, days=news_days):
                news_success += 1
        
        # Small delay between tickers
        time.sleep(0.5)
    
    print(f"\n{'='*50}")
    print(f"Batch complete.")
    if do_filings:
        print(f"Filings: {filing_success}/{len(tickers)} tickers processed")
    if do_news:
        print(f"News:    {news_success}/{len(tickers)} tickers with data")
    print(f"{'='*50}\n")
    
    # Retrain model after batch
    if do_filings:
        print("Retraining divergence model...")
        from signalon_pkg.signals.divergence import build_training_dataset, train_divergence_model, save_model
        df = build_training_dataset()
        if not df.empty and len(df) >= 4:
            model_data = train_divergence_model(df)
            if model_data:
                save_model(model_data)
                print(f"Model retrained: {model_data['n_samples']} samples, "
                      f"{model_data['train_accuracy']:.1%} accuracy")
        else:
            print(f"Not enough data for model training ({len(df) if not df.empty else 0} samples)")


def main():
    parser = argparse.ArgumentParser(description="SignalOn batch analyzer")
    parser.add_argument("--tickers", nargs="+", help="Specific tickers to analyze")
    parser.add_argument("--news-only", action="store_true", help="Only fetch news")
    parser.add_argument("--filings-only", action="store_true", help="Only analyze filings")
    parser.add_argument("--days", type=int, default=30, help="Days of news to fetch (default: 30)")
    args = parser.parse_args()
    
    tickers = args.tickers if args.tickers else DEFAULT_TICKERS
    do_filings = not args.news_only
    do_news = not args.filings_only
    
    run_batch(tickers, do_filings, do_news, news_days=args.days)


if __name__ == "__main__":
    main()