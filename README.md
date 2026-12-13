# ShortLab

Personal short-selling analysis and paper-trading terminal. Research and simulated trading only — no real-money order execution.

## Stack

- **Frontend:** React, TypeScript, Vite, Tailwind CSS, TradingView Lightweight Charts, Recharts, Lucide
- **Backend:** Python FastAPI, SQLite
- **Market data:** Alpaca Market Data API

## Setup

### 1. Alpaca keys

Copy `.env.example` to `backend/.env` and set:

```
ALPACA_API_KEY=your_key
ALPACA_API_SECRET=your_secret
ALPACA_DATA_URL=https://data.alpaca.markets
```

Use Alpaca paper or live **data** credentials. ShortLab never places real brokerage orders.

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 (proxies API to `:8002`)

### Incident catalog

Top nav **Incidents** opens the extensible research catalog (EAV metrics, comparison views, hypotheses). FAMI Dec 8–11 2026 is seeded as the first case.

## Market data (Alpaca Basic — free)

- **15m delayed mode:** historical `feed=sip` + `feed=boats` with `end` clamped ≥16 minutes behind now.
- **Replay mode:** explicit start/end window (same Basic delay rule).
- **Unified chart:** merges SIP (NMS) + BOATS (overnight ATS). Overlapping timestamps keep **SIP OHLCV only** — volumes are never summed across feeds.
- Feeds can also be viewed independently: SIP / BOATS.

UI toggles: `15m delayed` | `Replay`, and `Unified` | `SIP` | `BOATS`.

Preset: **FAMI Dec 7–9** replay loads minute bars including overnight/pause sessions.

## Default focus

Watchlist is seeded with **FAMI** (Farmmi Inc.) plus a few speculative tickers for short research.