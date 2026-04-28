CREATE TABLE IF NOT EXISTS earnings_sentiment (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    filing_date TEXT NOT NULL,
    form TEXT NOT NULL,

    sentiment_score REAL NOT NULL,
    positive REAL NOT NULL,
    neutral REAL NOT NULL,
    negative REAL NOT NULL,

    text_length INTEGER NOT NULL,
    source_url TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);