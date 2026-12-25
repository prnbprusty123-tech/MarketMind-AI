# MarketMind AI v2 — Indian Equity Intelligence

Real-data Indian stock market intelligence dashboard built with Python & Streamlit.

## Key Capabilities
- **All Listed NSE & BSE Companies:** Dynamically indexes the official NSE Equity Master (~2,000+ stocks) and BSE Active Equity List (~4,000+ stocks) with live Yahoo Finance fallback.
- **Real Market Data (Zero Fake/Hardcoded Prices):** Live/delayed quotes, OHLCV charts, Pivot Support & Resistance (S1/S2/R1/R2), EMA 20, SMA 50, Bollinger Bands, RSI 14, and optional real-time Upstox REST quote hook.
- **Real BSE Corporate Announcements & Indian Financial News:** Pulls official BSE filings and Indian business RSS feeds.
- **12-Agent Multi-AI Council:** Connects up to 10 permanent free-tier AI APIs (Google AI Studio, OpenRouter, Groq, Cerebras, Mistral, GitHub Models, SambaNova, NVIDIA NIM, Cohere, Cloudflare Workers AI) and runs 12 specialist analysts in parallel.
- **Self-Adapting Accuracy Loop:** Automatically grades expired forecasts against real closing prices and adjusts each AI agent's voting weight (`marketmind/self_adapt.py` + GitHub Actions daily workflow).

## Quick Start (Mac)
1. Copy `.env.example` to `.env` and paste 1 or more free API keys.
2. Double-click `run_mac.command` (or run `chmod +x run_mac.command && ./run_mac.command` in Terminal).
3. To save to GitHub, run `chmod +x push_to_github.command && ./push_to_github.command`.
4. To publish live for free, connect `https://github.com/prnbprusty123-tech/MarketMind-AI` on [share.streamlit.io](https://share.streamlit.io) and add your API keys in **Settings → Secrets**.
