"""
FinBERT-based sentiment analyzer for financial text.

FinBERT is a BERT model fine-tuned on financial communications.
It outputs a probability distribution over three classes:
    - positive
    - neutral
    - negative

This module wraps the model in a clean API for SignalOn.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

MODEL_NAME = "ProsusAI/finbert"
MAX_TOKENS = 512
LABELS = ["positive", "negative", "neutral"]


@dataclass
class SentimentScore:
    """Structured sentiment output for a single piece of text."""

    text: str
    label: str
    confidence: float
    positive: float
    negative: float
    neutral: float

    @property
    def signed_score(self) -> float:
        """A single number in [-1, 1] suitable for charts and aggregation."""
        return self.positive - self.negative


@lru_cache(maxsize=1)
def _load_model():
    """Load FinBERT once and cache it. First call downloads ~440MB."""
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)
    model.eval()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    return tokenizer, model, device


def score_text(text: str) -> SentimentScore:
    """Score a single string. Truncates to model max length."""
    if not text or not text.strip():
        return SentimentScore(text=text, label="neutral", confidence=1.0,
                              positive=0.0, negative=0.0, neutral=1.0)

    tokenizer, model, device = _load_model()

    inputs = tokenizer(
        text,
        return_tensors="pt",
        truncation=True,
        max_length=MAX_TOKENS,
        padding=True,
    ).to(device)

    with torch.no_grad():
        logits = model(**inputs).logits
        probs = torch.softmax(logits, dim=-1)[0].cpu().numpy()

    pos, neg, neu = float(probs[0]), float(probs[1]), float(probs[2])
    label_idx = int(probs.argmax())
    return SentimentScore(
        text=text,
        label=LABELS[label_idx],
        confidence=float(probs[label_idx]),
        positive=pos,
        negative=neg,
        neutral=neu,
    )


def score_batch(texts: Iterable[str], batch_size: int = 16) -> list[SentimentScore]:
    """Score many texts at once. Much faster than calling score_text in a loop."""
    texts = list(texts)
    if not texts:
        return []

    tokenizer, model, device = _load_model()
    results: list[SentimentScore] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        inputs = tokenizer(
            batch,
            return_tensors="pt",
            truncation=True,
            max_length=MAX_TOKENS,
            padding=True,
        ).to(device)

        with torch.no_grad():
            logits = model(**inputs).logits
            probs = torch.softmax(logits, dim=-1).cpu().numpy()

        for text, p in zip(batch, probs):
            pos, neg, neu = float(p[0]), float(p[1]), float(p[2])
            label_idx = int(p.argmax())
            results.append(SentimentScore(
                text=text,
                label=LABELS[label_idx],
                confidence=float(p[label_idx]),
                positive=pos,
                negative=neg,
                neutral=neu,
            ))

    return results


def score_long_document(text: str, chunk_size: int = 400, overlap: int = 40) -> SentimentScore:
    """
    Score a long document (like a full earnings call) by chunking,
    scoring each chunk, and averaging.

    Returns an aggregated SentimentScore representing the whole document.
    """
    words = text.split()
    if len(words) <= chunk_size:
        return score_text(text)

    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(words), step):
        chunk = " ".join(words[start:start + chunk_size])
        if chunk.strip():
            chunks.append(chunk)

    chunk_scores = score_batch(chunks)
    n = len(chunk_scores)

    avg_pos = sum(s.positive for s in chunk_scores) / n
    avg_neg = sum(s.negative for s in chunk_scores) / n
    avg_neu = sum(s.neutral for s in chunk_scores) / n

    probs = {"positive": avg_pos, "negative": avg_neg, "neutral": avg_neu}
    label = max(probs, key=probs.get)

    return SentimentScore(
        text=text[:200] + "..." if len(text) > 200 else text,
        label=label,
        confidence=probs[label],
        positive=avg_pos,
        negative=avg_neg,
        neutral=avg_neu,
    )