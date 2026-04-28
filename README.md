# SignalOn

**For any ticker, SignalOn shows you three signals in one view:**

1. **What management said** — earnings call NLP analysis using FinBERT
2. **What the crowd thinks** — live Reddit + news sentiment streaming
3. **What the price did** — actual returns at 1d, 1w, 1m post-event

It surfaces **divergences** — where management tone and market sentiment point in opposite directions — as high-conviction signals.

---

## Why this matters

Most sentiment tools score one source in isolation. SignalOn triangulates three independent signals and flags the moments they disagree. Historically, those disagreements precede outsized moves: management hedges while crowd cheers, or management is confident while crowd panics. Either way, somebody is wrong — and that's the trade.

Built as the real-time, equity-level companion to [MacroLens](https://your-macrolens-link.com), which provides macro regime context so signals are interpreted correctly across different market environments.

---

## Core features

### Earnings call analyzer
- Pulls transcripts from SEC EDGAR (free, public)
- Scores management tone with FinBERT across transcript sections
- Detects hedging language, confidence shifts, and key themes
- Searchable across companies and quarters

### Real-time sentiment feed
- WebSocket streams from Reddit (WSB, investing, stocks subs) and financial news RSS
- Per-ticker sentiment score updated continuously
- Rolling 24h, 7d, 30d sentiment trends
- Spike alerts when score or volume moves sharply

### Divergence detector
The core insight engine. Flags when management tone and crowd sentiment diverge beyond a threshold. ML model trained on historical (divergence → return) pairs.

### Post-event return tracker
For every past earnings call, shows actual 1d/1w/1m/3m returns. Validates whether transcript sentiment predicted the move. Backtest discipline mirrors MacroLens methodology.

### Macro regime overlay
Pulls macro regime classification (risk-on / risk-off / contraction) so signals are weighted by market context. A negative call tone in a bull market means something different than in a recession.

---

## Architecture

```
┌───────────────────────────────────────────────────────────┐
│                    Streamlit Frontend                      │
│            Plotly Visualizations · WebSocket UI            │
└──────────────────────────┬─────────────────────────────────┘
                           │
       ┌───────────────────┼───────────────────────┐
       │                   │                       │
       ▼                   ▼                       ▼
┌──────────────┐   ┌──────────────┐       ┌──────────────┐
│   NLP Engine │   │  Sentiment   │       │  Divergence  │
│   (FinBERT)  │   │   Streamer   │       │   Detector   │
│              │   │              │       │   (XGBoost)  │
└──────┬───────┘   └──────┬───────┘       └──────┬───────┘
       │                  │                      │
       └──────────────────┼──────────────────────┘
                          │
                          ▼
              ┌─────────────────────────┐
              │      Data Layer          │
              │  Transcripts · Sentiment │
              │  Returns · Watchlist     │
              └────────┬─────────────────┘
                       │
       ┌───────────────┼───────────────┬───────────────┐
       ▼                               ▼               ▼
┌──────────────┐               ┌──────────────┐  ┌──────────┐
│   SEC EDGAR  │               │  Reddit API  │  │ yfinance │
│ (Transcripts)│               │  News RSS    │  │ (Returns)│
└──────────────┘               └──────────────┘  └──────────┘
```

---

## Tech stack

| Layer | Technology |
|-------|-----------|
| Application Framework | Streamlit |
| Visualization | Plotly |
| NLP / Sentiment Models | FinBERT (HuggingFace Transformers) |
| Machine Learning | XGBoost · scikit-learn |
| Transcript Source | SEC EDGAR API |
| Crowd Sentiment | Reddit API (PRAW) · NewsAPI |
| Price Data | yfinance |
| Database | SQLite (dev) → PostgreSQL (prod) |
| Scheduling | APScheduler |
| Hosting | Streamlit Community Cloud |

---

## Quick start

```bash
git clone https://github.com/YOUR_USERNAME/signalon.git
cd signalon
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env  # add your API keys
streamlit run app.py
```

---

## Project structure

```
signalon/
├── app.py                      # Streamlit entry point
├── requirements.txt
├── .env.example
├── signalon/
│   ├── nlp/                    # FinBERT, transcript parsing
│   ├── data/                   # SEC EDGAR, yfinance, DB layer
│   ├── sentiment/              # Reddit, News, aggregation
│   ├── signals/                # Divergence detection, ML model
│   ├── ui/                     # Streamlit pages and components
│   └── utils/                  # Logging, config
├── tests/
├── scripts/                    # CLI tools, batch jobs
└── data/                       # Local SQLite, cached transcripts
```

---

## Roadmap

- [x] Project scaffold and FinBERT integration
- [ ] SEC EDGAR transcript pipeline
- [ ] Price return mapping
- [ ] Live Reddit sentiment stream
- [ ] News sentiment aggregator
- [ ] Divergence detection model
- [ ] Streamlit dashboard
- [ ] Watchlist and alerts
- [ ] Macro regime overlay (MacroLens integration)
- [ ] Public deployment

---

## Methodology

Full methodology documentation lives in [docs/methodology.md](docs/methodology.md) (coming soon). Every prediction is tagged with its data quality (real, curated, or estimated), following the same transparency principles as MacroLens.

---

## License

MIT
