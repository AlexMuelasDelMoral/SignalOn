"""
Market impact analyzer.

Maps news events to affected asset classes and directional impact.
Uses keyword-based rules to classify how news affects different markets.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal


ImpactDirection = Literal["bullish", "bearish", "neutral"]


@dataclass
class AssetImpact:
    """Single asset impact from a news event."""
    asset_class: str
    asset_name: str
    direction: ImpactDirection
    confidence: float  # 0.0 to 1.0


# Cross-asset impact rules
# Format: regex pattern → {asset_name: (direction, confidence)}
IMPACT_RULES = {
    # Monetary policy
    r"fed|federal reserve|interest rate hike|rate increase|hawkish|tighten": {
        "tech_stocks": ("bearish", 0.8),
        "growth_stocks": ("bearish", 0.7),
        "usd": ("bullish", 0.8),
        "gold": ("bearish", 0.6),
        "10y_yields": ("bullish", 0.9),
        "bonds": ("bearish", 0.8),
        "emerging_markets": ("bearish", 0.6),
    },
    r"rate cut|dovish|easing|lower rates|fed pivot": {
        "tech_stocks": ("bullish", 0.8),
        "growth_stocks": ("bullish", 0.7),
        "usd": ("bearish", 0.7),
        "gold": ("bullish", 0.7),
        "bonds": ("bullish", 0.7),
        "emerging_markets": ("bullish", 0.6),
    },
    
    # Energy / Oil
    r"opec|oil production|crude oil|oil price|energy crisis": {
        "oil": ("bullish", 0.8),
        "energy_stocks": ("bullish", 0.8),
        "xle": ("bullish", 0.8),
        "airlines": ("bearish", 0.6),
        "cad": ("bullish", 0.5),
        "rub": ("bullish", 0.5),
    },
    
    # China / Stimulus
    r"china stimulus|pboc|china infrastructure|china gdp|beijing announce": {
        "copper": ("bullish", 0.7),
        "steel": ("bullish", 0.7),
        "china_stocks": ("bullish", 0.8),
        "fxi": ("bullish", 0.8),
        "cny": ("bullish", 0.6),
        "iron_ore": ("bullish", 0.7),
        "emerging_markets": ("bullish", 0.5),
    },
    
    # Inflation
    r"inflation|cpi|pce|consumer prices|price pressure": {
        "gold": ("bullish", 0.7),
        "tips": ("bullish", 0.8),
        "bonds": ("bearish", 0.7),
        "real_estate": ("bearish", 0.6),
        "utilities": ("bearish", 0.5),
    },
    
    # Employment / Labor
    r"jobless claims|unemployment|nonfarm payroll|jobs report|labor market": {
        "sp500": ("bullish", 0.6),
        "consumer_discretionary": ("bullish", 0.6),
        "usd": ("bullish", 0.5),
    },
    
    # Tech earnings
    r"tech earnings|faang|magnificent seven|nvidia|apple earnings|microsoft earnings": {
        "qqq": ("bullish", 0.8),
        "tech_sector": ("bullish", 0.9),
        "growth_etfs": ("bullish", 0.7),
        "nasdaq": ("bullish", 0.8),
    },
    
    # Geopolitical risk
    r"war|conflict|invasion|sanctions|geopolitical|military": {
        "gold": ("bullish", 0.8),
        "vix": ("bullish", 0.9),
        "defense_stocks": ("bullish", 0.7),
        "oil": ("bullish", 0.6),
        "emerging_markets": ("bearish", 0.7),
        "sp500": ("bearish", 0.5),
    },
    
    # Banking / Credit
    r"bank crisis|credit crunch|bank failure|financial stress|liquidity": {
        "financials": ("bearish", 0.8),
        "xlf": ("bearish", 0.8),
        "regional_banks": ("bearish", 0.9),
        "gold": ("bullish", 0.6),
        "treasuries": ("bullish", 0.7),
    },
    
    # Dollar strength
    r"dollar strength|usd rally|strong dollar|greenback": {
        "emerging_markets": ("bearish", 0.7),
        "gold": ("bearish", 0.6),
        "commodities": ("bearish", 0.6),
        "us_exporters": ("bearish", 0.5),
    },
}


# Asset class display names
ASSET_DISPLAY_NAMES = {
    "tech_stocks": "Tech stocks",
    "growth_stocks": "Growth stocks",
    "usd": "USD",
    "gold": "Gold",
    "10y_yields": "10Y yields",
    "bonds": "Bonds",
    "emerging_markets": "Emerging markets",
    "oil": "Oil",
    "energy_stocks": "Energy stocks",
    "xle": "XLE (Energy ETF)",
    "airlines": "Airlines",
    "cad": "CAD",
    "rub": "RUB",
    "copper": "Copper",
    "steel": "Steel",
    "china_stocks": "China stocks",
    "fxi": "FXI (China ETF)",
    "cny": "CNY",
    "iron_ore": "Iron ore",
    "tips": "TIPS",
    "real_estate": "Real estate",
    "utilities": "Utilities",
    "sp500": "S&P 500",
    "consumer_discretionary": "Consumer discretionary",
    "qqq": "QQQ",
    "tech_sector": "Tech sector",
    "growth_etfs": "Growth ETFs",
    "nasdaq": "Nasdaq",
    "vix": "VIX",
    "defense_stocks": "Defense stocks",
    "financials": "Financials",
    "xlf": "XLF (Financials ETF)",
    "regional_banks": "Regional banks",
    "treasuries": "Treasuries",
    "commodities": "Commodities",
    "us_exporters": "US exporters",
}


# Asset class categories for filtering
ASSET_CATEGORIES = {
    "equities": ["tech_stocks", "growth_stocks", "energy_stocks", "china_stocks", 
                 "sp500", "consumer_discretionary", "tech_sector", "nasdaq", 
                 "defense_stocks", "financials", "regional_banks", "us_exporters"],
    "etfs": ["xle", "fxi", "qqq", "growth_etfs", "xlf"],
    "bonds": ["bonds", "10y_yields", "tips", "treasuries"],
    "commodities": ["oil", "gold", "copper", "steel", "iron_ore"],
    "fx": ["usd", "cad", "rub", "cny"],
    "other": ["vix", "real_estate", "utilities", "airlines", "emerging_markets"],
}


def analyze_impact(title: str, summary: str = "") -> list[AssetImpact]:
    """
    Analyze a news article and return affected assets.
    
    Returns a list of AssetImpact objects representing which assets
    are affected and in which direction.
    """
    text = f"{title} {summary}".lower()
    impacts: dict[str, AssetImpact] = {}
    
    for pattern, asset_rules in IMPACT_RULES.items():
        if re.search(pattern, text, re.IGNORECASE):
            for asset_name, (direction, confidence) in asset_rules.items():
                # If asset already has an impact, keep the higher confidence one
                if asset_name in impacts:
                    if confidence > impacts[asset_name].confidence:
                        impacts[asset_name] = AssetImpact(
                            asset_class=_get_asset_category(asset_name),
                            asset_name=asset_name,
                            direction=direction,
                            confidence=confidence,
                        )
                else:
                    impacts[asset_name] = AssetImpact(
                        asset_class=_get_asset_category(asset_name),
                        asset_name=asset_name,
                        direction=direction,
                        confidence=confidence,
                    )
    
    return list(impacts.values())


def _get_asset_category(asset_name: str) -> str:
    """Determine which category an asset belongs to."""
    for category, assets in ASSET_CATEGORIES.items():
        if asset_name in assets:
            return category
    return "other"


def get_display_name(asset_name: str) -> str:
    """Get human-readable display name for an asset."""
    return ASSET_DISPLAY_NAMES.get(asset_name, asset_name.replace("_", " ").title())


def format_impact_tag(impact: AssetImpact) -> str:
    """Format an impact as a display tag with direction arrow."""
    arrow = "↑" if impact.direction == "bullish" else "↓" if impact.direction == "bearish" else "→"
    return f"{get_display_name(impact.asset_name)} {arrow}"