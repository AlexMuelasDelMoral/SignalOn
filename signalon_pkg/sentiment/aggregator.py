"""
Sentiment aggregator for news articles.

Takes a list of news articles and computes aggregate sentiment metrics:
- Overall sentiment (positive/negative/neutral)
- Average signed score
- Article volume
- Sentiment distribution
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from signalon_pkg.nlp.finbert import score_batch, SentimentScore
from signalon_pkg.sentiment.news import NewsArticle


@dataclass
class AggregatedSentiment:
    """Aggregate sentiment metrics for a ticker over a time window."""
    
    ticker: str
    article_count: int
    time_window_hours: int
    
    # Aggregate scores
    avg_positive: float
    avg_negative: float
    avg_neutral: float
    avg_signed_score: float
    
    # Distribution
    positive_count: int
    negative_count: int
    neutral_count: int
    
    # Dominant sentiment
    dominant_label: str
    dominant_confidence: float
    
    # Individual article scores (for detailed view)
    article_scores: list[tuple[NewsArticle, SentimentScore]]
    
    @property
    def sentiment_strength(self) -> str:
        """Classify overall sentiment strength."""
        abs_score = abs(self.avg_signed_score)
        if abs_score < 0.1:
            return "neutral"
        elif abs_score < 0.3:
            return "mild"
        elif abs_score < 0.5:
            return "moderate"
        else:
            return "strong"


def aggregate_sentiment_for_ticker(
    ticker: str,
    articles: list[NewsArticle],
    time_window_hours: int = 24,
) -> AggregatedSentiment:
    """
    Score all articles with FinBERT and compute aggregate metrics.
    
    Returns an AggregatedSentiment object with overall scores and distribution.
    """
    if not articles:
        return AggregatedSentiment(
            ticker=ticker,
            article_count=0,
            time_window_hours=time_window_hours,
            avg_positive=0.0,
            avg_negative=0.0,
            avg_neutral=1.0,
            avg_signed_score=0.0,
            positive_count=0,
            negative_count=0,
            neutral_count=0,
            dominant_label="neutral",
            dominant_confidence=1.0,
            article_scores=[],
        )
    
    # Extract text from articles
    texts = [a.text_for_sentiment for a in articles]
    
    # Batch score with FinBERT
    scores = score_batch(texts)
    
    # Pair articles with their scores
    article_scores = list(zip(articles, scores))
    
    # Compute aggregates
    n = len(scores)
    avg_pos = sum(s.positive for s in scores) / n
    avg_neg = sum(s.negative for s in scores) / n
    avg_neu = sum(s.neutral for s in scores) / n
    avg_signed = sum(s.signed_score for s in scores) / n
    
    # Count distribution
    pos_count = sum(1 for s in scores if s.label == "positive")
    neg_count = sum(1 for s in scores if s.label == "negative")
    neu_count = sum(1 for s in scores if s.label == "neutral")
    
    # Determine dominant sentiment
    counts = {
        "positive": pos_count,
        "negative": neg_count,
        "neutral": neu_count,
    }
    dominant_label = max(counts, key=counts.get)
    
    # Average confidence for dominant class
    dominant_scores = [s.confidence for s in scores if s.label == dominant_label]
    dominant_confidence = sum(dominant_scores) / len(dominant_scores) if dominant_scores else 0.0
    
    return AggregatedSentiment(
        ticker=ticker,
        article_count=n,
        time_window_hours=time_window_hours,
        avg_positive=avg_pos,
        avg_negative=avg_neg,
        avg_neutral=avg_neu,
        avg_signed_score=avg_signed,
        positive_count=pos_count,
        negative_count=neg_count,
        neutral_count=neu_count,
        dominant_label=dominant_label,
        dominant_confidence=dominant_confidence,
        article_scores=article_scores,
    )


def detect_sentiment_spike(
    current: AggregatedSentiment,
    baseline_avg_score: float = 0.0,
    spike_threshold: float = 0.3,
) -> bool:
    """
    Detect if current sentiment represents a significant spike vs baseline.
    
    A spike occurs when:
    - Absolute signed score differs from baseline by more than threshold
    - Article volume is above a minimum (at least 3 articles)
    
    Returns True if a spike is detected.
    """
    if current.article_count < 3:
        return False
    
    delta = abs(current.avg_signed_score - baseline_avg_score)
    return delta > spike_threshold