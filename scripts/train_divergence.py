"""
Train the divergence detection model on existing analyzed filings.

Run this script after analyzing several filings and fetching news sentiment
for the same tickers. The more data you have, the better the model.

Minimum recommended: 10 analyzed filings with news sentiment.

Usage:
    python scripts/train_divergence.py
"""

import sys
from pathlib import Path

# Add parent directory to path so we can import signalon
sys.path.insert(0, str(Path(__file__).parent.parent))

from signalon_pkg.signals.divergence import (
    build_training_dataset,
    train_divergence_model,
    save_model,
)


def main():
    print("Building training dataset from database...")
    df = build_training_dataset()
    
    if df.empty:
        print("\n❌ No training data found.")
        print("\nTo build a dataset, you need to:")
        print("  1. Analyze several filings in 'Filing Analyzer'")
        print("  2. Fetch news sentiment for those same tickers in 'Live Sentiment'")
        print("  3. Make sure return data has been computed (1-month returns required)")
        return
    
    print(f"\nFound {len(df)} training samples.")
    print("\nDataset preview:")
    print(df[["ticker", "filing_date", "mgmt_tone_score", 
              "news_sentiment_score", "divergence_magnitude", 
              "divergence_type", "return_1m", "return_direction"]].head(10))
    
    print("\n" + "="*60)
    print("Class distribution:")
    print(df["return_direction"].value_counts())
    
    print("\nDivergence type distribution:")
    print(df["divergence_type"].value_counts())
    
    if len(df) < 10:
        print(f"\n⚠️  Only {len(df)} samples. Need at least 10 for training.")
        print("Analyze more filings to improve the model.")
        return
    
    print("\n" + "="*60)
    print("Training XGBoost classifier...")
    
    model_data = train_divergence_model(df)
    
    if model_data is None:
        print("❌ Training failed.")
        return
    
    print(f"\n✅ Model trained successfully!")
    print(f"   Samples: {model_data['n_samples']}")
    print(f"   Training accuracy: {model_data['train_accuracy']:.1%}")
    
    if model_data['cv_accuracy'] is not None:
        print(f"   Cross-validation accuracy: {model_data['cv_accuracy']:.1%}")
        
        if model_data['cv_accuracy'] > 0.6:
            print("\n   🎯 CV accuracy > 60% — model has predictive signal!")
        elif model_data['cv_accuracy'] > 0.5:
            print("\n   📊 CV accuracy > 50% — slight edge over random.")
        else:
            print("\n   ⚠️  CV accuracy below 50% — model needs more/better data.")
    else:
        print("   (Cross-validation skipped — need 20+ samples)")
    
    save_model(model_data)
    print(f"\n💾 Model saved to data/divergence_model.pkl")
    print("\nThe Divergence Signals page will now show predictions.")


if __name__ == "__main__":
    main()