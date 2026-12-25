import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from marketmind.ai_council import get_active_providers, run_12_agent_council
from marketmind.config import AI_PROVIDERS, APP_NAME, APP_TAGLINE, GITHUB_REPO_URL, format_inr
from marketmind.db import (
    add_watchlist,
    get_agent_weights,
    get_predictions,
    get_watchlist,
    init_db,
    remove_watchlist,
    save_council_prediction,
)
from marketmind.market_data import (
    compute_support_resistance_and_ranges,
    get_bse_announcements,
    get_history_with_indicators,
    get_real_quote,
    scan_live_basket,
)
from marketmind.news import fetch_company_news
from marketmind.self_adapt import evaluate_and_adapt
from marketmind.universe import (
    PEER_SUPPLY_CHAIN_MAP,
    SCREENER_BASKET,
    fetch_all_listed_indian_companies,
    search_indian_companies,
)

st.set_page_config(page_title=APP_NAME, page_icon="📈", layout="wide")
init_db()

@st.cache_data(ttl=86400, show_spinner=False)
def load_universe():
    return fetch_all_listed_indian_companies()

@st.cache_data(ttl=300, show_spinner=False)
def load_screener_data():
    return scan_live_basket(SCREENER_BASKET)

universe_df = load_universe()

top_left, top_right = st.columns([2.2, 1.5])
with top_left:
    st.title("📈 MarketMind AI")
    st.caption(f"{APP_TAGLINE} • {len(universe_df):,} NSE & BSE Listed Equities Indexed")

with top_right:
    search_query = st.text_input(
        "🔍 Search ANY NSE / BSE Listed Company (Name, Symbol, or BSE Code)",
        placeholder="e.g. Reliance, 500325, Tata Elxsi, IRCTC, Zomato...",
        key="universal_search",
    )
    if search_query.strip():
        hits = search_indian_companies(search_query, universe_df, limit=15)
        if not hits.empty:
            options = [
                f"{r['name']} — {r['symbol']} ({r['exchange']}{(' | BSE:' + r['bse_code']) if r['bse_code'] else ''})"
                for _, r in hits.iterrows()
            ]
            chosen = st.selectbox("Matching Listed Companies", options, key="search_select")
            idx = options.index(chosen)
            picked = hits.iloc[idx]
            if st.button("Open Company Deep-Dive", type="primary", use_container_width=True):
                st.session_state["selected_symbol"] = picked["symbol"]
                st.session_state["selected_bse"] = picked["bse_code"]
                st.session_state["active_view"] = "Company Deep-Dive"
                st.rerun()
        else:
            st.warning("No exact match in cached list. Try typing the exact ticker with .NS or .BO (e.g. TCS.NS).")

st.divider()

with st.sidebar:
    st.markdown("### 🗂️ Market Screener Categories")
    st.caption("Every category splits into Large Cap, Mid Cap & Small Cap.")

    categories = [
        "Market Capitalization",
        "Most Selling Today",
        "Most Buying Today",
        "Most Profitable (Gainers)",
        "Most Loss (Losers)",
        "Sector-Wise",
        "AI Research Signals",
    ]
    selected_category = st.session_state.get("selected_category", "Market Capitalization")
    selected_cap = st.session_state.get("selected_cap", "Large Cap")
    active_view = st.session_state.get("active_view", "Screener")

    for cat in categories:
        with st.expander(cat, expanded=(cat == selected_category and active_view == "Screener")):
            for cap in ["Large Cap", "Mid Cap", "Small Cap"]:
                if st.button(f"• {cap}", key=f"nav_{cat}_{cap}", use_container_width=True):
                    st.session_state["selected_category"] = cat
                    st.session_state["selected_cap"] = cap
                    st.session_state["active_view"] = "Screener"
                    st.rerun()

    st.divider()
    st.markdown("### 🤖 AI Engine & Self-Adaptation")
    active_providers = get_active_providers()
    st.metric("Connected Free AI APIs", f"{len(active_providers)} / {len(AI_PROVIDERS)}")

    if st.button("🔌 12-AI Connector Hub (Free Links)", use_container_width=True):
        st.session_state["active_view"] = "AI Hub"
        st.rerun()
    if st.button("🧠 Self-Adapting Accuracy Tracker", use_container_width=True):
        st.session_state["active_view"] = "Accuracy"
        st.rerun()
    if st.button("⭐ My Watchlist", use_container_width=True):
        st.session_state["active_view"] = "Watchlist"
        st.rerun()

    st.divider()
    st.caption("Research prototype using real NSE/BSE & Yahoo Finance feeds. Not SEBI-registered investment advice.")

active_view = st.session_state.get("active_view", "Screener")

if active_view == "Screener":
    cat = st.session_state.get("selected_category", "Market Capitalization")
    cap = st.session_state.get("selected_cap", "Large Cap")
    st.subheader(f"{cat} → {cap}")

    with st.spinner("Fetching real NSE/BSE prices and volumes..."):
        df = load_screener_data()

    if df.empty:
        st.error("Unable to fetch live market snapshot right now. Check your internet connection or try searching a symbol above.")
    else:
        sub = df[df["Cap"] == cap].copy()

        if cat == "Most Selling Today":
            sub = sub.sort_values(by="Pressure Score", ascending=True)
        elif cat == "Most Buying Today":
            sub = sub.sort_values(by="Pressure Score", ascending=False)
        elif cat == "Most Profitable (Gainers)":
            sub = sub.sort_values(by="Change %", ascending=False)
        elif cat == "Most Loss (Losers)":
            sub = sub.sort_values(by="Change %", ascending=True)
        elif cat == "Sector-Wise":
            sectors = sorted(sub["Sector"].unique().tolist())
            chosen_sector = st.selectbox("Filter Sector", ["All Sectors"] + sectors)
            if chosen_sector != "All Sectors":
                sub = sub[sub["Sector"] == chosen_sector]
            sub = sub.sort_values(by="Change %", ascending=False)
        elif cat == "AI Research Signals":
            horizon_tab = st.radio(
                "Research Horizon (Educational Momentum & Volatility Screening)",
                ["Intraday Watch", "Short-Term (1–4 Weeks)", "Long-Term Core"],
                horizontal=True,
            )
            st.info("Ranked using real volume surge & momentum metrics. Click any stock below to run the full 12-AI Council debate before forming any thesis.")
            if horizon_tab == "Intraday Watch":
                sub = sub.sort_values(by="Vol Ratio", ascending=False)
            elif horizon_tab == "Short-Term (1–4 Weeks)":
                sub = sub.sort_values(by="Pressure Score", ascending=False)
            else:
                sub = sub.sort_values(by="Price (₹)", ascending=False)

        st.dataframe(sub, use_container_width=True, hide_index=True)

        st.markdown("#### Open Any Stock Above for Full Technicals, BSE Filings & 12-AI Council")
        pick_cols = st.columns(4)
        for i, (_, r) in enumerate(sub.head(8).iterrows()):
            if pick_cols[i % 4].button(f"{r['Symbol']} ({r['Change %']:+.2f}%)", key=f"open_{r['Symbol']}", use_container_width=True):
                st.session_state["selected_symbol"] = r["Symbol"]
                st.session_state["selected_bse"] = r["BSE Code"]
                st.session_state["active_view"] = "Company Deep-Dive"
                st.rerun()

elif active_view == "Company Deep-Dive":
    sym = st.session_state.get("selected_symbol", "RELIANCE.NS")
    bse_code = st.session_state.get("selected_bse", "")

    if not bse_code:
        raw = sym.replace(".NS", "").replace(".BO", "")
        match = universe_df[(universe_df["raw_symbol"] == raw) & (universe_df["bse_code"] != "")]
        if not match.empty:
            bse_code = str(match.iloc[0]["bse_code"])

    with st.spinner(f"Loading real market data, BSE filings & news for {sym}..."):
        quote = get_real_quote(sym)

    if quote.get("status") not in ("OK", "LIVE"):
        st.error(f"Could not load real market data for {sym}: {quote.get('error', 'Unknown error')}")
    else:
        hdr_l, hdr_r = st.columns([3, 1])
        with hdr_l:
            st.subheader(f"{quote['name']} ({quote['symbol']})")
            st.caption(f"Source: {quote['source']} • Updated: {quote['timestamp']} • BSE Code: {bse_code or 'Auto-Lookup'}")
        with hdr_r:
            if st.button("⭐ Add to Watchlist", use_container_width=True):
                add_watchlist(quote["symbol"])
                st.success("Saved to watchlist.")

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Latest Price", f"₹{quote['price']:,.2f}", f"{quote['change_pct']:+.2f}%")
        m2.metric("Market Cap", format_inr(quote.get("market_cap")), quote.get("cap_tier", ""))
        m3.metric("P/E Ratio", f"{quote['pe_ratio']:.2f}" if quote.get("pe_ratio") else "N/A")
        m4.metric("52W High / Low", f"₹{quote.get('high_52w') or 'N/A'} / ₹{quote.get('low_52w') or 'N/A'}")
        m5.metric("Volume", f"{quote.get('volume', 0):,}")

        st.markdown("### 📊 Live Technical Chart — Support, Resistance & Indicators")
        c_per, c_sr, c_ema, c_bb = st.columns([1.2, 1, 1, 1])
        period = c_per.selectbox("Timeframe", ["5d", "1mo", "3mo", "6mo", "1y", "2y", "5y"], index=3)
        show_sr = c_sr.checkbox("Support & Resistance (S1/S2/R1/R2)", value=True)
        show_ma = c_ema.checkbox("EMA 20 & SMA 50", value=True)
        show_bb = c_bb.checkbox("Bollinger Bands", value=False)

        hist = get_history_with_indicators(sym, period=period)
        tech = compute_support_resistance_and_ranges(hist)

        if not hist.empty:
            fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.06, row_heights=[0.74, 0.26])
            fig.add_trace(
                go.Candlestick(
                    x=hist.index, open=hist["Open"], high=hist["High"], low=hist["Low"], close=hist["Close"], name="Price"
                ),
                row=1, col=1,
            )
            if show_ma:
                fig.add_trace(go.Scatter(x=hist.index, y=hist["EMA20"], name="EMA 20", line=dict(color="#38BDF8", width=1.5)), row=1, col=1)
                fig.add_trace(go.Scatter(x=hist.index, y=hist["SMA50"], name="SMA 50", line=dict(color="#F59E0B", width=1.5)), row=1, col=1)
            if show_bb:
                fig.add_trace(go.Scatter(x=hist.index, y=hist["BB_Upper"], name="BB Upper", line=dict(color="#94A3B8", dash="dot", width=1)), row=1, col=1)
                fig.add_trace(go.Scatter(x=hist.index, y=hist["BB_Lower"], name="BB Lower", line=dict(color="#94A3B8", dash="dot", width=1)), row=1, col=1)
            if show_sr and tech:
                for label, val, col in [("R2", tech["r2"], "#EF4444"), ("R1", tech["r1"], "#F87171"), ("S1", tech["s1"], "#34D399"), ("S2", tech["s2"], "#10B981")]:
                    fig.add_hline(y=val, line_dash="dash", line_color=col, annotation_text=f"{label}: ₹{val}", row=1, col=1)

            fig.add_trace(go.Scatter(x=hist.index, y=hist["RSI14"], name="RSI (14)", line=dict(color="#A78BFA", width=1.6)), row=2, col=1)
            fig.add_hline(y=70, line_dash="dot", line_color="#EF4444", row=2, col=1)
            fig.add_hline(y=30, line_dash="dot", line_color="#10B981", row=2, col=1)
            fig.update_layout(height=540, template="plotly_dark", xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=20, b=10))
            st.plotly_chart(fig, use_container_width=True)

            st.markdown("#### 📐 Volatility-Implied Statistical Price Ranges (Real Historical Volatility)")
            r_cols = st.columns(4)
            for i, (h_label, (lo, hi)) in enumerate(tech.get("ranges", {}).items()):
                r_cols[i].metric(f"{h_label} Range", f"₹{lo:,.2f} – ₹{hi:,.2f}", f"Vol {tech['daily_vol_pct']}%/day")

        announcements = get_bse_announcements(bse_code=bse_code, company_name=quote["name"], limit=8)
        news = fetch_company_news(quote["name"], limit=10)
        peers = PEER_SUPPLY_CHAIN_MAP.get(quote.get("sector"), {"rivals": [], "supplementary": []})

        t_ai, t_bse, t_news = st.tabs(["🤖 12-AI Council Debate (Live)", "🏛️ BSE Corporate Filings", "📰 Live News & Ripple Map"])

        with t_ai:
            st.write(f"**Active Free AI Providers:** {', '.join([p['name'] for p in get_active_providers()]) or 'None connected yet'}")
            horizon_choice = st.selectbox(
                "Log & Auto-Grade Forecast Horizon",
                [("1 Day", 1), ("1 Week", 7), ("1 Month", 30)],
                format_func=lambda x: x[0],
            )
            if st.button("🚀 Run Live 12-AI Council Debate & Save to Self-Adapting Log", type="primary"):
                with st.spinner("Running 12 specialist AI agents in parallel across connected free providers..."):
                    result = run_12_agent_council(quote, tech, announcements, news, peers)
                st.session_state["last_council"] = result
                if result.get("status") == "OK":
                    h_label, h_days = horizon_choice
                    lo, hi = tech.get("ranges", {}).get(h_label, (quote["price"] * 0.95, quote["price"] * 1.05))
                    save_council_prediction(
                        symbol=quote["symbol"],
                        horizon_days=h_days,
                        horizon_label=h_label,
                        entry_price=quote["price"],
                        predicted_direction=result["consensus_direction"],
                        expected_low=lo,
                        expected_high=hi,
                        confidence=result["confidence"],
                        consensus_summary=result["judge_summary"],
                        agent_votes=result["agents"],
                    )
                    st.success("12-AI Consensus saved to SQLite! It will be auto-graded once the horizon expires.")

            res = st.session_state.get("last_council")
            if res:
                if res.get("status") != "OK":
                    st.warning(res.get("message"))
                else:
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Weighted AI Consensus", res["consensus_direction"])
                    c2.metric("Weighted Score (-1 to +1)", f"{res['weighted_score']:+.3f}")
                    c3.metric("Avg Confidence", f"{res['confidence']}%")
                    st.markdown("#### ⚖️ Chief Consensus Judge Synthesis")
                    st.markdown(res["judge_summary"])
                    st.markdown("#### 👥 Individual 12-Agent Perspectives & Adaptive Weights")
                    agent_df = pd.DataFrame([
                        {
                            "Specialist Agent": a["agent_name"],
                            "AI Provider": a["provider"],
                            "Weight": a["weight"],
                            "Stance": a["stance"],
                            "Conf %": a["confidence"],
                            "Key Reasoning": a["reasoning"],
                            "Ripple Effect (Rivals/Suppliers)": a["ripple_effect"],
                        }
                        for a in res["agents"]
                    ])
                    st.dataframe(agent_df, use_container_width=True, hide_index=True)

        with t_bse:
            if announcements:
                for a in announcements:
                    st.markdown(f"**{a['headline']}**")
                    pdf_link = f" • [Open Official BSE PDF]({a['pdf_url']})" if a.get("pdf_url") else ""
                    st.caption(f"{a['date']} • {a['category']}{pdf_link}")
            else:
                st.info("No recent BSE filings returned for this scrip code (BSE occasionally rate-limits automated requests from cloud IPs).")

        with t_news:
            if peers.get("rivals") or peers.get("supplementary"):
                st.markdown(f"**Tracked Rivals:** {', '.join(peers.get('rivals', [])) or 'N/A'}")
                st.markdown(f"**Supplementary Goods / Value-Chain Drivers:** {', '.join(peers.get('supplementary', [])) or 'N/A'}")
                st.divider()
            if news:
                for n in news:
                    st.markdown(f"**[{n['title']}]({n['link']})**")
                    st.caption(f"{n['source']} • {n['published']}")
            else:
                st.info("No RSS headlines matched right now.")

elif active_view == "AI Hub":
    st.subheader("🔌 Free AI Provider Connector Hub (No Credit Card Required)")
    st.write("Sign in with your Gmail/GitHub on any of these free developer portals, copy the free API key, and paste it into your `.env` file (locally) or **Streamlit Cloud → Settings → Secrets** (online). The 12-Agent Council automatically distributes roles across every connected key.")

    rows = []
    for p in AI_PROVIDERS:
        connected = bool(get_secret(p["env_key"]))
        rows.append({
            "Status": "✅ Connected" if connected else "⚪ Not Added Yet",
            "Free AI Provider": p["name"],
            "Env Variable": p["env_key"],
            "Default Free Model": p["model"],
            "Role Strength": p["strength"],
            "1-Click Signup URL": p["signup_url"],
        })
    st.dataframe(
        pd.DataFrame(rows),
        use_container_width=True,
        hide_index=True,
        column_config={"1-Click Signup URL": st.column_config.LinkColumn("Get Free API Key")},
    )
    st.info(f"GitHub Repository Target: {GITHUB_REPO_URL} — Keep your real `.env` file local (it is ignored by `.gitignore`) so your free keys stay private.")

elif active_view == "Accuracy":
    st.subheader("🧠 Self-Adapting Accuracy & Agent Weight Engine")
    st.write("Every 12-AI Council forecast is timestamped and checked against real closing prices once its horizon expires. Agents that predict accurately automatically gain higher voting weight; inaccurate agents lose weight.")

    if st.button("🔄 Evaluate Expired Predictions & Adapt Weights Now", type="primary"):
        report = evaluate_and_adapt()
        st.success(f"Checked! Graded {report['graded_now']} expired predictions (Direction hits: {report['direction_hits']}, Range hits: {report['range_hits']}).")

    weights = list(get_agent_weights().values())
    st.markdown("### Current Adaptive Agent Weights")
    st.dataframe(pd.DataFrame(weights), use_container_width=True, hide_index=True)

    preds = get_predictions(limit=100)
    st.markdown("### Timestamped Prediction Audit Log")
    if preds:
        pdf = pd.DataFrame(preds)
        evaluated = pdf[pdf["evaluated"] == 1]
        if not evaluated.empty:
            c1, c2, c3 = st.columns(3)
            c1.metric("Evaluated Forecasts", len(evaluated))
            c2.metric("Real Direction Accuracy", f"{evaluated['direction_hit'].mean() * 100:.1f}%")
            c3.metric("Real Range Hit Rate", f"{evaluated['range_hit'].mean() * 100:.1f}%")
        st.dataframe(
            pdf[["created_at", "symbol", "horizon_label", "entry_price", "predicted_direction", "expected_low", "expected_high", "actual_price", "direction_hit", "range_hit"]],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No AI Council forecasts logged yet. Open any company and click 'Run Live 12-AI Council Debate'.")

elif active_view == "Watchlist":
    st.subheader("⭐ My Watchlist")
    wl = get_watchlist()
    if not wl:
        st.info("Your watchlist is empty. Search any Indian company in the top-right bar to add it.")
    else:
        for sym in wl:
            q = get_real_quote(sym)
            c1, c2, c3, c4 = st.columns([2, 2, 1.5, 1])
            c1.write(f"**{sym}** — {q.get('name', sym)}")
            c2.write(f"₹{q.get('price', 'N/A')} ({q.get('change_pct', 0):+.2f}%)")
            if c3.button("Deep-Dive", key=f"wl_open_{sym}"):
                st.session_state["selected_symbol"] = sym
                st.session_state["active_view"] = "Company Deep-Dive"
                st.rerun()
            if c4.button("Remove", key=f"wl_rm_{sym}"):
                remove_watchlist(sym)
                st.rerun()
