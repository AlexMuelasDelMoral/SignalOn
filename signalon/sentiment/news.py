"""
Financial news RSS feed aggregator.

Fetches headlines from major financial news sources and filters by ticker mentions.
Uses free, public RSS feeds — no API keys required.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import feedparser
import requests


# Major financial news RSS feeds (all free, public)
NEWS_FEEDS = {
    "yahoo_finance": "https://finance.yahoo.com/news/rssindex",
    "reuters_business": "https://www.reutersagency.com/feed/?taxonomy=best-topics&post_type=best",
    "cnbc": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "marketwatch": "http://feeds.marketwatch.com/marketwatch/topstories/",
    "seeking_alpha": "https://seekingalpha.com/feed.xml",
}


@dataclass
class NewsArticle:
    """Structured news article from RSS feed."""
    
    source: str
    title: str
    link: str
    published: datetime
    summary: Optional[str] = None
    
    @property
    def text_for_sentiment(self) -> str:
        """Combined text to run through FinBERT."""
        if self.summary:
            return f"{self.title}. {self.summary}"
        return self.title


def fetch_feed(feed_url: str, source_name: str, max_articles: int = 50) -> list[NewsArticle]:
    """
    Fetch and parse a single RSS feed.
    
    Returns a list of NewsArticle objects, newest first.
    """
    try:
        # Set a timeout and user agent
        headers = {"User-Agent": "SignalOn/0.1 (Financial Research Tool)"}
        response = requests.get(feed_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        feed = feedparser.parse(response.content)
        articles: list[NewsArticle] = []
        
        for entry in feed.entries[:max_articles]:
            # Parse published date
            published = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                published = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
            else:
                published = datetime.now(timezone.utc)
            
            # Extract summary/description
            summary = None
            if hasattr(entry, "summary"):
                summary = entry.summary[:500]  # Truncate long summaries
            
            articles.append(NewsArticle(
                source=source_name,
                title=entry.title,
                link=entry.link,
                published=published,
                summary=summary,
            ))
        
        return articles
    
    except Exception as e:
        print(f"Error fetching {source_name}: {e}")
        return []


def fetch_all_news(max_per_source: int = 30) -> list[NewsArticle]:
    """
    Fetch news from all configured sources.
    
    Returns combined list of articles, sorted by published date (newest first).
    """
    all_articles: list[NewsArticle] = []
    
    for source_name, feed_url in NEWS_FEEDS.items():
        articles = fetch_feed(feed_url, source_name, max_per_source)
        all_articles.extend(articles)
    
    # Sort by published date, newest first
    all_articles.sort(key=lambda x: x.published, reverse=True)
    
    return all_articles


def filter_by_ticker(articles: list[NewsArticle], ticker: str) -> list[NewsArticle]:
    """
    Filter articles that mention a specific ticker symbol or company name.
    
    Uses simple regex matching on ticker symbol (case-insensitive).
    For better results, you'd also match common company names.
    """
    ticker_upper = ticker.upper()
    
    # Common company name mappings (extend this as needed)
    COMPANY_NAMES = {
        "AAPL": ["Apple", "iPhone", "iPad", "Mac"],
        "TSLA": ["Tesla", "Elon Musk"],
        "MSFT": ["Microsoft", "Azure", "Windows"],
        "GOOGL": ["Google", "Alphabet", "YouTube"],
        "AMZN": ["Amazon", "AWS", "Bezos"],
        "NVDA": ["Nvidia", "Jensen Huang"],
        "META": ["Meta", "Facebook", "Instagram", "Zuckerberg"],
        "NFLX": ["Netflix"],
    }
    
    company_keywords = COMPANY_NAMES.get(ticker_upper, [])
    
    matched: list[NewsArticle] = []
    
    for article in articles:
        text = f"{article.title} {article.summary or ''}".lower()
        
        # Match ticker symbol (with word boundaries to avoid partial matches)
        ticker_pattern = rf'\b{re.escape(ticker_upper)}\b'
        if re.search(ticker_pattern, text, re.IGNORECASE):
            matched.append(article)
            continue
        
        # Match company keywords
        for keyword in company_keywords:
            if keyword.lower() in text:
                matched.append(article)
                break
    
    return matched


def get_news_for_ticker(ticker: str, hours_back: int = 24, max_per_source: int = 30) -> list[NewsArticle]:
    """
    Convenience function: fetch all news and filter by ticker.
    
    Returns articles from the last `hours_back` hours that mention the ticker.
    """
    all_news = fetch_all_news(max_per_source)
    filtered = filter_by_ticker(all_news, ticker)
    
    # Filter by time window
    cutoff = datetime.now(timezone.utc).timestamp() - (hours_back * 3600)
    recent = [a for a in filtered if a.published.timestamp() >= cutoff]
    
    return recent