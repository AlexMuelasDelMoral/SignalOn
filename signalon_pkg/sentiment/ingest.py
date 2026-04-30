from signalon_pkg.data.edgar import fetch_latest_10q_text
from signalon_pkg.nlp.finbert import score_long_document
from signalon_pkg.sentiment.db import get_conn

def ingest_ticker(ticker: str):
    filing = fetch_latest_10q_text(ticker)
    sentiment = score_long_document(filing["text"])

    conn = get_conn()
    cur = conn.cursor()

    cur.execute(
    """
    INSERT INTO earnings_sentiment
    (ticker, filing_date, form,
     sentiment_score, positive, neutral, negative,
     text_length, source_url)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
    (
        ticker.upper(),
        filing["filing_date"],
        filing["form"],
        sentiment.signed_score,
        sentiment.positive,
        sentiment.neutral,
        sentiment.negative,
        len(filing["text"]),
        filing["url"],
    )
)
