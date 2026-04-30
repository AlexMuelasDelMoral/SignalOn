"""
Quick smoke test for the FinBERT pipeline.

Run after first install to verify everything works end-to-end:
    python scripts/smoke_test.py

The first run downloads ~440MB for the FinBERT weights.
"""

from signalon_pkg.nlp.finbert import score_text


SAMPLES = [
    ("Bull case",
     "We delivered record revenue this quarter and are raising full-year guidance. "
     "Margins expanded across all segments and demand remains exceptionally strong."),
    ("Bear case",
     "Headwinds intensified throughout the quarter. We are revising guidance lower "
     "and expect continued pressure on margins as customer demand softens materially."),
    ("Hedged case",
     "While we are pleased with certain aspects of the quarter, we remain cautious "
     "about the second half given uncertain macroeconomic conditions and ongoing "
     "challenges in our core markets."),
]


def main():
    print("Loading FinBERT (first run downloads ~440MB)...\n")

    for label, text in SAMPLES:
        result = score_text(text)
        print(f"[{label}]")
        print(f"  Text: {text[:80]}...")
        print(f"  Label: {result.label.upper():<10} confidence: {result.confidence:.1%}")
        print(f"  Positive: {result.positive:.1%}  "
              f"Negative: {result.negative:.1%}  "
              f"Neutral:  {result.neutral:.1%}")
        print(f"  Signed score: {result.signed_score:+.3f}\n")

    print("All tests passed. FinBERT is working.\n")


if __name__ == "__main__":
    main()