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
    "yahoo_finance_top": "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^GSPC&region=US&lang=en-US",
    "cnbc_top": "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "cnbc_business": "https://www.cnbc.com/id/10001147/device/rss/rss.html",
    "cnbc_finance": "https://www.cnbc.com/id/10000664/device/rss/rss.html",
    "cnbc_markets": "https://www.cnbc.com/id/15839135/device/rss/rss.html",
    "marketwatch": "http://feeds.marketwatch.com/marketwatch/topstories/",
    "marketwatch_realtime": "http://feeds.marketwatch.com/marketwatch/realtimeheadlines/",
    "marketwatch_marketpulse": "http://feeds.marketwatch.com/marketwatch/marketpulse/",
    "seeking_alpha": "https://seekingalpha.com/feed.xml",
    "investing_com": "https://www.investing.com/rss/news.rss",
    "investing_com_stocks": "https://www.investing.com/rss/news_25.rss",
    "investing_com_economy": "https://www.investing.com/rss/news_14.rss",
    "investing_com_commodities": "https://www.investing.com/rss/news_11.rss",
    "investing_com_forex": "https://www.investing.com/rss/news_1.rss",
    "ft_markets": "https://www.ft.com/markets?format=rss",
    "wsj_markets": "https://feeds.a.dj.com/rss/RSSMarketsMain.xml",
    "wsj_business": "https://feeds.a.dj.com/rss/RSSWSJD.xml",
    "bloomberg_markets": "https://feeds.bloomberg.com/markets/news.rss",
    "reuters_business": "https://www.reutersagency.com/feed/?best-topics=business-finance&post_type=best",
    "ap_business": "https://feeds.apnews.com/rss/apf-business",
    "nasdaq": "https://www.nasdaq.com/feed/rssoutbound?category=Markets",
}


# Company name mappings for ticker filtering
COMPANY_NAMES = {
    # Mega cap tech
    "AAPL": ["Apple", "iPhone", "iPad", "Mac", "Tim Cook"],
    "MSFT": ["Microsoft", "Azure", "Windows", "Satya Nadella"],
    "GOOGL": ["Google", "Alphabet", "YouTube", "Sundar Pichai"],
    "GOOG": ["Google", "Alphabet"],
    "AMZN": ["Amazon", "AWS", "Andy Jassy"],
    "META": ["Meta", "Facebook", "Instagram", "WhatsApp", "Zuckerberg"],
    "NVDA": ["Nvidia", "Jensen Huang", "GPU"],
    "TSLA": ["Tesla", "Elon Musk", "Cybertruck"],
    # Other tech
    "NFLX": ["Netflix"],
    "AMD": ["AMD", "Advanced Micro Devices", "Lisa Su"],
    "INTC": ["Intel"],
    "ORCL": ["Oracle"],
    "CRM": ["Salesforce"],
    "ADBE": ["Adobe"],
    "AVGO": ["Broadcom"],
    "QCOM": ["Qualcomm"],
    "CSCO": ["Cisco"],
    "IBM": ["IBM"],
    "PYPL": ["PayPal"],
    # Financial
    "JPM": ["JPMorgan", "Jamie Dimon", "JP Morgan"],
    "BAC": ["Bank of America"],
    "WFC": ["Wells Fargo"],
    "GS": ["Goldman Sachs"],
    "MS": ["Morgan Stanley"],
    "C": ["Citigroup", "Citi"],
    "BLK": ["BlackRock"],
    "SCHW": ["Charles Schwab", "Schwab"],
    "V": ["Visa"],
    "MA": ["Mastercard"],
    "AXP": ["American Express", "Amex"],
    # Energy
    "XOM": ["Exxon", "ExxonMobil"],
    "CVX": ["Chevron"],
    "COP": ["ConocoPhillips"],
    "SLB": ["Schlumberger"],
    # Healthcare
    "JNJ": ["Johnson & Johnson"],
    "PFE": ["Pfizer"],
    "UNH": ["UnitedHealth"],
    "ABBV": ["AbbVie"],
    "MRK": ["Merck"],
    "LLY": ["Eli Lilly", "Lilly"],
    "TMO": ["Thermo Fisher"],
    # Consumer
    "WMT": ["Walmart"],
    "HD": ["Home Depot"],
    "PG": ["Procter & Gamble", "P&G"],
    "KO": ["Coca-Cola", "Coke"],
    "PEP": ["PepsiCo", "Pepsi"],
    "MCD": ["McDonald's"],
    "NKE": ["Nike"],
    "SBUX": ["Starbucks"],
    "DIS": ["Disney"],
    "COST": ["Costco"],
    # Industrial
    "BA": ["Boeing"],
    "CAT": ["Caterpillar"],
    "GE": ["General Electric"],
    "HON": ["Honeywell"],
    "UPS": ["UPS"],
    "RTX": ["Raytheon"],
    # Auto
    "F": ["Ford"],
    "GM": ["General Motors"],
    "RIVN": ["Rivian"],
    # Crypto / Fintech
    "COIN": ["Coinbase"],
    "MSTR": ["MicroStrategy"],
    "SQ": ["Square", "Block"],
    "SHOP": ["Shopify"],
    "UBER": ["Uber"],
    "ABNB": ["Airbnb"],
    "PLTR": ["Palantir"],
    "SNOW": ["Snowflake"],
    # Semis
    "TSM": ["TSMC", "Taiwan Semiconductor"],
    "ASML": ["ASML"],
    "MU": ["Micron"],
    # ETFs
    "SPY": ["S&P 500", "SPY"],
    "QQQ": ["Nasdaq", "QQQ"],
    "GLD": ["Gold ETF", "GLD"],
    "TLT": ["Treasury ETF", "TLT"],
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


def fetch_feed(
    feed_url: str,
    source_name: str,
    max_articles: int = 50,
) -> list[NewsArticle]:
    """Fetch and parse a single RSS feed."""
    try:
        headers = {"User-Agent": "SignalOn/0.1 (Financial Research Tool)"}
        response = requests.get(feed_url, headers=headers, timeout=10)
        response.raise_for_status()
        
        feed = feedparser.parse(response.content)
        articles: list[NewsArticle] = []
        
        for entry in feed.entries[:max_articles]:
            published = None
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                published = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                published = datetime(*entry.updated_parsed[:6], tzinfo=timezone.utc)
            else:
                published = datetime.now(timezone.utc)
            
            summary = None
            if hasattr(entry, "summary"):
                # Strip HTML tags from summary
                clean = re.sub(r'<[^>]+>', '', entry.summary)
                summary = clean[:500]
            
            articles.append(NewsArticle(
                source=source_name,
                title=entry.title,
                link=entry.link,
                published=published,
                summary=summary,
            ))
        
        return articles
    
    except Exception as e:
        return []


def fetch_all_news(max_per_source: int = 50) -> list[NewsArticle]:
    """
    Fetch news from all configured sources.
    Returns combined list sorted by published date, newest first.
    """
    all_articles: list[NewsArticle] = []
    
    for source_name, feed_url in NEWS_FEEDS.items():
        articles = fetch_feed(feed_url, source_name, max_per_source)
        all_articles.extend(articles)
    
    all_articles.sort(key=lambda x: x.published, reverse=True)
    return all_articles


def filter_by_ticker(
    articles: list[NewsArticle],
    ticker: str,
) -> list[NewsArticle]:
    """Filter articles that mention a specific ticker or company name."""
    ticker_upper = ticker.upper()
    company_keywords = COMPANY_NAMES.get(ticker_upper, [])
    
    matched: list[NewsArticle] = []
    
    for article in articles:
        text = f"{article.title} {article.summary or ''}".lower()
        
        # Match ticker symbol with word boundaries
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


def get_news_for_ticker(
    ticker: str,
    hours_back: int = 720,  # Default: 30 days
    max_per_source: int = 50,
) -> list[NewsArticle]:
    """
    Fetch all news and filter by ticker.
    
    Default window is 30 days (720 hours) for better data coverage.
    Falls back to all available articles if none found in window.
    """
    all_news = fetch_all_news(max_per_source)
    filtered = filter_by_ticker(all_news, ticker)
    
    if not filtered:
        return []
    
    # Filter by time window
    cutoff = datetime.now(timezone.utc).timestamp() - (hours_back * 3600)
    recent = [a for a in filtered if a.published.timestamp() >= cutoff]
    
    # Return recent if we have them, else all matches as fallback
    return recent if recent else filtered[:50]