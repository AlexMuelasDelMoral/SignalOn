from signalon_pkg.sentiment.ingest import ingest_ticker

tickers = [
    "AAPL", "MSFT", "GOOGL", "AMZN", "META",
    "NVDA", "TSLA", "JPM", "BAC", "XOM",
]

for t in tickers:
    ingest_ticker(t)
    print(f"Ingested {t}")