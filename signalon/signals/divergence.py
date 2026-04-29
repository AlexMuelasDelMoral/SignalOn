"""
Divergence detection model.

Identifies when management tone and news sentiment disagree, then predicts
if the divergence is likely to lead to positive or negative forward returns.

Uses XGBoost trained on historical (filing, sentiment, returns) tuples.
"""

from __future__ import annotations

import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

MODEL_PATH = Path("data/divergence_model.pkl")


@dataclass
class DivergenceSignal:
    """A detected divergence between management tone and crowd sentiment."""
    
    ticker: str
    filing_date: str
    mgmt_tone_score: float       # -1 to +1
    news_sentiment_score: float  # -1 to +1
    divergence_magnitude: float  # absolute gap between them
    divergence_type: str         # "mgmt_bullish_crowd_bearish", etc.
    predicted_direction: Optional[str] = None  # "up", "down", or None if no model
    prediction_confidence: Optional[float] = None
    actual_return_1m: Optional[float] = None  # for backtesting
    

def classify_divergence(mgmt_score: float, news_score: float) -> str:
    """
    Classify the type of divergence.
    
    Returns one of:
    - "aligned_bullish": both positive
    - "aligned_bearish": both negative
    - "mgmt_bullish_crowd_bearish": mgmt positive, crowd negative
    - "mgmt_bearish_crowd_bullish": mgmt negative, crowd positive
    - "neutral": neither has strong signal
    """
    threshold = 0.15  # minimum to count as a directional signal
    
    mgmt_bullish = mgmt_score > threshold
    mgmt_bearish = mgmt_score < -threshold
    news_bullish = news_score > threshold
    news_bearish = news_score < -threshold
    
    if mgmt_bullish and news_bullish:
        return "aligned_bullish"
    elif mgmt_bearish and news_bearish:
        return "aligned_bearish"
    elif mgmt_bullish and news_bearish:
        return "mgmt_bullish_crowd_bearish"
    elif mgmt_bearish and news_bullish:
        return "mgmt_bearish_crowd_bullish"
    else:
        return "neutral"


def calculate_divergence_magnitude(mgmt_score: float, news_score: float) -> float:
    """
    Calculate the magnitude of divergence between two sentiment scores.
    
    Returns a value 0 to 2.0 (max possible gap between -1 and +1).
    """
    return abs(mgmt_score - news_score)


def build_training_dataset() -> pd.DataFrame:
    """
    Build a training dataset from all analyzed filings in the database.
    
    Returns a DataFrame with columns:
    - mgmt_tone_score, news_sentiment_score, divergence_magnitude
    - divergence_type (encoded), return_1m (target)
    """
    from signalon.data.database import get_conn
    
    with get_conn() as conn:
        # Join filings, sentiment, and returns
        query = """
            SELECT 
                f.id as filing_id,
                f.ticker,
                f.filing_date,
                s.signed_score as mgmt_tone_score,
                r.return_1m,
                r.return_3m
            FROM filings f
            INNER JOIN sentiment_scores s ON f.id = s.filing_id
            INNER JOIN price_returns r ON f.id = r.filing_id
            WHERE r.return_1m IS NOT NULL
        """
        
        rows = conn.execute(query).fetchall()
        
        if not rows:
            return pd.DataFrame()
        
        df = pd.DataFrame([dict(row) for row in rows])
    
    # For each filing, look up news sentiment from around that date
    # For simplicity, we use the most recent news sentiment for that ticker
    news_scores = []
    for _, row in df.iterrows():
        news_score = get_news_score_for_ticker_near_date(
            row["ticker"], row["filing_date"]
        )
        news_scores.append(news_score)
    
    df["news_sentiment_score"] = news_scores
    
    # Drop rows without news data
    df = df.dropna(subset=["news_sentiment_score"])
    
    if df.empty:
        return df
    
    # Compute divergence features
    df["divergence_magnitude"] = df.apply(
        lambda r: calculate_divergence_magnitude(
            r["mgmt_tone_score"], r["news_sentiment_score"]
        ), axis=1
    )
    
    df["divergence_type"] = df.apply(
        lambda r: classify_divergence(
            r["mgmt_tone_score"], r["news_sentiment_score"]
        ), axis=1
    )
    
    # Target: did the stock go up in the next month?
    df["return_direction"] = (df["return_1m"] > 0).astype(int)
    
    return df


def get_news_score_for_ticker_near_date(ticker: str, date_str: str) -> Optional[float]:
    """
    Get news sentiment score for a ticker near a given date.
    
    For training, we use the most recent cached news sentiment.
    In production with more data, we'd want sentiment from the actual time window.
    """
    from signalon.data.database import get_conn
    
    with get_conn() as conn:
        row = conn.execute("""
            SELECT avg_signed_score FROM news_sentiment 
            WHERE ticker = ?
            ORDER BY fetched_at DESC LIMIT 1
        """, (ticker,)).fetchone()
        
        if row:
            return row["avg_signed_score"]
        return None


def train_divergence_model(df: pd.DataFrame) -> Optional[dict]:
    """
    Train an XGBoost model to predict return direction from divergence features.
    
    Requires at least 10 samples to attempt training.
    Returns dict with model and metadata, or None if not enough data.
    """
    if len(df) < 10:
        return None
    
    from xgboost import XGBClassifier
    from sklearn.model_selection import cross_val_score
    
    # Encode divergence_type as one-hot
    type_dummies = pd.get_dummies(df["divergence_type"], prefix="div")
    
    feature_df = pd.concat([
        df[["mgmt_tone_score", "news_sentiment_score", "divergence_magnitude"]],
        type_dummies
    ], axis=1)
    
    X = feature_df.values
    y = df["return_direction"].values
    
    # Train model
    model = XGBClassifier(
        n_estimators=50,
        max_depth=3,
        learning_rate=0.1,
        random_state=42,
        eval_metric="logloss",
    )
    
    model.fit(X, y)
    
    # Cross-validation accuracy (if we have enough data)
    cv_accuracy = None
    if len(df) >= 20:
        try:
            scores = cross_val_score(model, X, y, cv=min(5, len(df) // 4), scoring="accuracy")
            cv_accuracy = float(scores.mean())
        except Exception:
            pass
    
    # Training accuracy
    train_accuracy = float((model.predict(X) == y).mean())
    
    return {
        "model": model,
        "feature_columns": feature_df.columns.tolist(),
        "n_samples": len(df),
        "train_accuracy": train_accuracy,
        "cv_accuracy": cv_accuracy,
    }


def save_model(model_data: dict):
    """Save the trained model to disk."""
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model_data, f)


def load_model() -> Optional[dict]:
    """Load the trained model from disk. Returns None if no model exists."""
    if not MODEL_PATH.exists():
        return None
    
    with open(MODEL_PATH, "rb") as f:
        return pickle.load(f)


def predict_divergence_direction(
    mgmt_score: float,
    news_score: float,
) -> Optional[tuple[str, float]]:
    """
    Predict the direction of returns given current divergence features.
    
    Returns (direction, confidence) tuple, or None if no model is loaded.
    """
    model_data = load_model()
    if model_data is None:
        return None
    
    model = model_data["model"]
    feature_cols = model_data["feature_columns"]
    
    div_type = classify_divergence(mgmt_score, news_score)
    div_magnitude = calculate_divergence_magnitude(mgmt_score, news_score)
    
    # Build feature vector matching training schema
    features = {
        "mgmt_tone_score": mgmt_score,
        "news_sentiment_score": news_score,
        "divergence_magnitude": div_magnitude,
    }
    
    # Add one-hot encoding for divergence_type
    for col in feature_cols:
        if col.startswith("div_"):
            type_name = col.replace("div_", "")
            features[col] = 1 if type_name == div_type else 0
    
    # Ensure feature order matches training
    feature_vector = np.array([[features.get(col, 0) for col in feature_cols]])
    
    # Predict
    probs = model.predict_proba(feature_vector)[0]
    direction = "up" if probs[1] > 0.5 else "down"
    confidence = float(max(probs))
    
    return direction, confidence


def get_current_divergences() -> list[DivergenceSignal]:
    """
    Get all current divergence signals from the database.
    
    Returns a list of DivergenceSignal objects with predictions if model is loaded.
    """
    from signalon.data.database import get_conn
    
    with get_conn() as conn:
        # Get all tickers that have both filing sentiment and news sentiment
        query = """
            SELECT 
                f.ticker,
                f.filing_date,
                s.signed_score as mgmt_tone_score,
                ns.avg_signed_score as news_sentiment_score,
                r.return_1m
            FROM filings f
            INNER JOIN sentiment_scores s ON f.id = s.filing_id
            INNER JOIN news_sentiment ns ON f.ticker = ns.ticker
            LEFT JOIN price_returns r ON f.id = r.filing_id
            WHERE ns.fetched_at = (
                SELECT MAX(fetched_at) FROM news_sentiment WHERE ticker = f.ticker
            )
            ORDER BY f.filing_date DESC
        """
        
        rows = conn.execute(query).fetchall()
    
    signals = []
    for row in rows:
        mgmt_score = row["mgmt_tone_score"]
        news_score = row["news_sentiment_score"]
        
        div_type = classify_divergence(mgmt_score, news_score)
        div_magnitude = calculate_divergence_magnitude(mgmt_score, news_score)
        
        # Try to predict
        prediction = predict_divergence_direction(mgmt_score, news_score)
        if prediction:
            pred_direction, pred_confidence = prediction
        else:
            pred_direction, pred_confidence = None, None
        
        signals.append(DivergenceSignal(
            ticker=row["ticker"],
            filing_date=row["filing_date"],
            mgmt_tone_score=mgmt_score,
            news_sentiment_score=news_score,
            divergence_magnitude=div_magnitude,
            divergence_type=div_type,
            predicted_direction=pred_direction,
            prediction_confidence=pred_confidence,
            actual_return_1m=row["return_1m"],
        ))
    
    # Sort by divergence magnitude (biggest disagreements first)
    signals.sort(key=lambda x: x.divergence_magnitude, reverse=True)
    
    return signals