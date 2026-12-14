from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import math
import re
from typing import Any

import httpx


@dataclass(frozen=True)
class FaqItem:
    id: str
    category: str
    question: str
    keywords: tuple[str, ...]
    beginner_answer: str
    pro_answer: str
    related_nav: str | None = None
    related_label: str | None = None


FAQ_ITEMS: tuple[FaqItem, ...] = (
    FaqItem(
        id="getting_started",
        category="Getting Started",
        question="What is TrendNew and how do I use it?",
        keywords=("trendnew", "start", "guide", "how to use", "overview", "platform", "what is"),
        beginner_answer=(
            "TrendNew is a global market intelligence and research platform. Use the sidebar or press Ctrl+K "
            "to search any stock, ETF, bond, crypto, forex pair, index, or commodity, then open its Asset Intelligence page "
            "for plain-language explanations, charts, risks, and Buy/Hold/Sell research."
        ),
        pro_answer=(
            "TrendNew unifies multi-asset market data, deterministic Python technical/risk/fixed-income engines, "
            "smart-money structure (BOS/CHoCH, order blocks, FVGs), scenario-based Decision Intelligence, and portfolio/backtest "
            "workflows under one traceable provenance layer."
        ),
        related_nav="dashboard",
        related_label="Open Dashboard",
    ),
    FaqItem(
        id="universal_search",
        category="Search & Discovery",
        question="How do I search for stocks, ETFs, bonds, crypto, or forex?",
        keywords=("search", "find", "symbol", "ticker", "isin", "cusip", "figi", "ctrl+k", "discover"),
        beginner_answer=(
            "Click the top search bar or press Ctrl+K anywhere in TrendNew. You can search by company name (e.g. NVIDIA), "
            "ticker (NVDA, SPY, BTC-USD), ISIN, CUSIP, or exchange, and filter by asset class."
        ),
        pro_answer=(
            "Press Ctrl+K to query the dynamic Asset Master across symbol, name, ISIN, FIGI, CUSIP, exchange, and currency. "
            "Selecting any result opens the Universal Asset Intelligence workspace with asset-specific analytics."
        ),
        related_nav="asset_intelligence",
        related_label="Open Asset Intelligence",
    ),
    FaqItem(
        id="data_freshness",
        category="Data & Freshness",
        question="Why does some data say Delayed, Cached, or Unavailable instead of Real-Time?",
        keywords=("real time", "realtime", "delayed", "cached", "stale", "unavailable", "null", "price", "freshness"),
        beginner_answer=(
            "TrendNew never invents prices or financial ratios. Free/public market feeds (such as Yahoo Finance or Frankfurter) "
            "often carry a short exchange delay or update periodically. If a provider is down or doesn't supply a metric "
            "(like certain corporate fundamentals or regional yields), TrendNew honestly marks it Unavailable."
        ),
        pro_answer=(
            "Every quote and candle carries provenance metadata: FRESH, DELAYED, CACHED, STALE, or UNAVAILABLE, along with "
            "provider name, provider_timestamp, fetched_at, and data_age_seconds. TrendNew enforces a zero-fabrication policy: "
            "missing feeds return explicit Unavailable statuses rather than fallback mock numbers."
        ),
        related_nav="settings",
        related_label="Check Provider Health",
    ),
    FaqItem(
        id="bonds_yields",
        category="Bonds & Fixed Income",
        question="Why are some Indian or global bonds showing Unavailable?",
        keywords=("bond", "bonds", "india", "g-sec", "in10y", "treasury", "yield", "duration", "coupon", "maturity"),
        beginner_answer=(
            "US Treasury yields (like US02Y and US10Y) and Treasury securities are fetched from public feeds, while some regional "
            "sovereign bonds (such as India 10-Year G-Sec) do not have a free real-time public feed configured yet. "
            "When live quotes are unavailable, TrendNew marks them Unavailable instead of showing fake yields."
        ),
        pro_answer=(
            "Fixed-income analytics compute YTM, Macaulay/Modified Duration, Convexity, and +100 bps rate sensitivity in Python "
            "from verified bond metadata and yields. Instruments without an active upstream feed (e.g. IN10Y without a licensed "
            "CCIL/RBI/FIMMDA adapter) report UNAVAILABLE."
        ),
        related_nav="bonds",
        related_label="Open Bonds",
    ),
    FaqItem(
        id="forex_crypto",
        category="Forex & Crypto",
        question="How are Forex and Cryptocurrency prices updated?",
        keywords=("forex", "currency", "fx", "crypto", "bitcoin", "ethereum", "pair", "24/7", "exchange rate"),
        beginner_answer=(
            "Cryptocurrencies trade 24/7 and update via live/periodic crypto and Yahoo Finance feeds. Forex pairs update during "
            "global currency market hours (Sunday evening to Friday evening UTC) and can be synced anytime from the market page."
        ),
        pro_answer=(
            "Crypto and FX spots are routed through the multi-provider MarketDataRouter with automatic WebSocket/REST polling, "
            "deduplicated Asset Master symbols, and explicit session/delay tagging."
        ),
        related_nav="forex",
        related_label="Open Forex",
    ),
    FaqItem(
        id="investment_vs_trading",
        category="Decision Intelligence",
        question="What is the difference between Investment Mode and Trading Mode?",
        keywords=("buy", "hold", "sell", "investment mode", "trading mode", "decision", "scenario", "bullish", "bearish"),
        beginner_answer=(
            "Investment Mode looks at the long-term picture (business quality, valuation, long-term trend, and multi-year risk). "
            "Trading Mode looks at short-term price action (momentum, support/resistance, and volatility). They are kept separate "
            "so a short-term dip isn't confused with a long-term fundamental change."
        ),
        pro_answer=(
            "TrendNew decouples horizon evaluation: Investment Mode weights macro/fundamental proxies, long-horizon drawdown, and "
            "200-EMA regime; Trading Mode weights RSI(14), MACD, ADX(14), BOS/CHoCH structure, and ATR-based risk/reward. "
            "Both emit supporting evidence, contradicting evidence, and explicit invalidation levels."
        ),
        related_nav="asset_intelligence",
        related_label="Open Asset Intelligence",
    ),
    FaqItem(
        id="beginner_vs_pro",
        category="Modes & Experience",
        question="What does Beginner Mode vs Pro Mode change?",
        keywords=("beginner", "pro", "mode", "toggle", "simple", "advanced", "explain"),
        beginner_answer=(
            "Beginner Mode translates financial jargon into plain English, highlights key risks, and keeps charts clean. "
            "Pro Mode unlocks full quantitative metrics, institutional ratios, market-structure events, and raw model diagnostics. "
            "You can switch anytime in the top header."
        ),
        pro_answer=(
            "Beginner and Pro modes share identical verified backend calculations. The UI adapts presentation density—exposing "
            "plain-language summaries in Beginner Mode and full indicator matrices, VaR/Sortino, and model metadata in Pro Mode."
        ),
    ),
    FaqItem(
        id="technical_smc",
        category="Technical Analysis",
        question="How are RSI, MACD, Bollinger Bands, and Smart Money Concepts (BOS/CHoCH) calculated?",
        keywords=("rsi", "macd", "bollinger", "atr", "vwap", "bos", "choch", "smart money", "order block", "fvg", "indicator"),
        beginner_answer=(
            "All technical indicators and chart signals are calculated mathematically on the server from real historical price "
            "candles—never guessed by an AI. RSI measures momentum, MACD tracks trend shifts, and BOS/CHoCH marks where price "
            "breaks key highs or lows."
        ),
        pro_answer=(
            "Indicators (EMA 20/50/200, RSI-14, MACD, Stochastic, ADX-14, ATR-14, Bollinger Bands, VWAP) and Smart Money "
            "structures (swing highs/lows, Break of Structure, Change of Character, Order Blocks, Fair Value Gaps, liquidity sweeps) "
            "are computed deterministically in Python (`app/engines/`) over validated OHLCV bars."
        ),
        related_nav="ai_analysis",
        related_label="Open AI Analysis",
    ),
    FaqItem(
        id="auth_401",
        category="Account & Authentication",
        question="Why do Portfolio, Backtesting, Alerts, or Discovery jobs ask me to Sign In?",
        keywords=("401", "unauthorized", "sign in", "login", "register", "account", "backtest", "portfolio", "alert"),
        beginner_answer=(
            "Market data, search, and Asset Intelligence are free to browse without an account. Personal features like saving "
            "your Portfolio, Watchlists, Price Alerts, Research Notes, and running Backtests require signing in (click 'Sign In / "
            "Register' at the top right) so your data stays private to your account."
        ),
        pro_answer=(
            "User-scoped mutations and workspace endpoints (`/api/v1/backtests/run`, `/api/v1/workspace/*`, admin discovery) "
            "enforce JWT Bearer authentication for user data isolation. Use the top-right 'Sign In / Register' button to obtain a token."
        ),
        related_nav="backtesting",
        related_label="Open Backtesting",
    ),
    FaqItem(
        id="backtesting_risk",
        category="Portfolio & Backtesting",
        question="How do Backtesting and Portfolio Stress Testing work?",
        keywords=("backtest", "backtesting", "strategy", "sharpe", "drawdown", "var", "stress test", "position sizing"),
        beginner_answer=(
            "Backtesting lets you test simple rules (like moving-average crossovers) on real historical prices to see how they "
            "performed in the past, including maximum loss (drawdown). Stress Testing estimates how your portfolio might react to "
            "market shocks."
        ),
        pro_answer=(
            "The backtesting engine evaluates historical OHLCV series with deterministic return, Sharpe, Sortino, max drawdown, "
            "and trade-count statistics. Portfolio analytics compute allocation weights, stress-test scenarios, and 95% daily VaR."
        ),
        related_nav="portfolio",
        related_label="Open Portfolio",
    ),
    FaqItem(
        id="asset_discovery",
        category="Search & Discovery",
        question="How does Automatic Asset Discovery work?",
        keywords=("discovery", "new stock", "ipo", "sync", "synchronize", "catalogue", "admin", "provider"),
        beginner_answer=(
            "TrendNew automatically syncs new stocks, ETFs, bonds, and cryptocurrencies from connected data providers without "
            "hardcoding lists. You can view sync status and provider health in Settings."
        ),
        pro_answer=(
            "The Asset Discovery Scheduler runs incremental and full reconciliation jobs across configured providers, deduplicating "
            "via ISIN/FIGI/exchange+symbol and tracking lifecycle states (Discovered, Verified, Active, Delisted) in the Asset Master."
        ),
        related_nav="settings",
        related_label="Open Settings & Health",
    ),
    FaqItem(
        id="ai_faq_local",
        category="AI Assistant",
        question="Is this AI FAQ Assistant free and private? Does it need an API key?",
        keywords=("free", "local", "ollama", "api key", "cost", "privacy", "ai assistant", "faq", "offline"),
        beginner_answer=(
            "Yes! This FAQ Assistant runs 100% locally on your TrendNew backend for free—no OpenAI/Gemini API key or subscription "
            "is needed. If you also run Ollama locally on port 11434, TrendNew can optionally use your local model to phrase answers."
        ),
        pro_answer=(
            "The FAQ engine uses a zero-cost local TF-IDF/BM25 semantic retriever grounded in TrendNew's verified documentation. "
            "It optionally integrates with a local Ollama daemon (`http://127.0.0.1:11434`) when running, with instant offline fallback."
        ),
    ),
    FaqItem(
        id="financial_advice_disclaimer",
        category="Policy & Safety",
        question="Does TrendNew provide personalized financial advice or execute trades?",
        keywords=("advice", "financial advice", "broker", "trade", "execute", "guarantee", "profit", "disclaimer"),
        beginner_answer=(
            "No. TrendNew is an educational and analytical research tool—not a licensed financial advisor or brokerage. "
            "Buy-Leaning, Hold-Leaning, and Sell-Leaning labels summarize data signals and risks to support your own research."
        ),
        pro_answer=(
            "TrendNew is strictly an analytical and educational decision-support platform. Classifications are deterministic, "
            "evidence-backed assessments with explicit invalidation criteria and are not personalized investment advice."
        ),
    ),
)

_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from",
    "how", "i", "in", "is", "it", "me", "my", "of", "on", "or", "the", "this", "to", "use",
    "what", "when", "where", "why", "with", "you", "your",
}


def _tokenize(text: str) -> list[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return [t for t in tokens if len(t) > 1 and t not in _STOP_WORDS]


def _build_idf(items: tuple[FaqItem, ...]) -> dict[str, float]:
    doc_freq: dict[str, int] = {}
    n_docs = len(items)
    for item in items:
        doc_text = f"{item.category} {item.question} {' '.join(item.keywords)} {item.beginner_answer} {item.pro_answer}"
        unique_tokens = set(_tokenize(doc_text))
        for tok in unique_tokens:
            doc_freq[tok] = doc_freq.get(tok, 0) + 1
    return {
        tok: math.log((n_docs + 1) / (df + 1)) + 1.0
        for tok, df in doc_freq.items()
    }


_IDF_MAP = _build_idf(FAQ_ITEMS)


def _score_faq(query: str, item: FaqItem) -> float:
    q_lower = query.lower().strip()
    q_tokens = _tokenize(q_lower)
    if not q_tokens:
        return 0.0

    q_text_tokens = set(_tokenize(item.question))
    k_text_tokens = set(_tokenize(" ".join(item.keywords)))
    body_tokens = set(_tokenize(f"{item.category} {item.beginner_answer} {item.pro_answer}"))

    score = 0.0
    for tok in q_tokens:
        idf = _IDF_MAP.get(tok, 1.0)
        if tok in k_text_tokens:
            score += 3.2 * idf
        if tok in q_text_tokens:
            score += 2.6 * idf
        if tok in body_tokens:
            score += 1.0 * idf

    # Exact phrase bonus on keywords
    for kw in item.keywords:
        if " " in kw and kw in q_lower:
            score += 4.5

    return round(score, 3)


def list_faq_topics(mode: str = "beginner") -> list[dict[str, Any]]:
    return [
        {
            "id": item.id,
            "category": item.category,
            "question": item.question,
            "answer": item.pro_answer if mode == "pro" else item.beginner_answer,
            "related_nav": item.related_nav,
            "related_label": item.related_label,
        }
        for item in FAQ_ITEMS
    ]


async def _try_ollama_answer(question: str, top_faqs: list[tuple[FaqItem, float]], mode: str) -> str | None:
    """Optionally use a free local Ollama instance if running on 127.0.0.1:11434."""
    context_lines = [
        f"Q: {item.question}\nA: {item.pro_answer if mode == 'pro' else item.beginner_answer}"
        for item, _ in top_faqs
    ]
    prompt = (
        "You are TrendNew's concise, accurate local FAQ assistant. "
        "Answer the user's question using ONLY the verified TrendNew FAQ facts below. "
        "Do not invent features or financial advice.\n\n"
        + "\n\n".join(context_lines)
        + f"\n\nUser Question: {question}\nConcise Answer:"
    )
    try:
        async with httpx.AsyncClient(timeout=0.5) as client:
            tags_resp = await client.get("http://127.0.0.1:11434/api/tags")
            if tags_resp.status_code != 200:
                return None
            models = tags_resp.json().get("models") or []
            if not models:
                return None
            model_name = models[0].get("name")
            if not model_name:
                return None
        async with httpx.AsyncClient(timeout=8.0) as client:
            gen_resp = await client.post(
                "http://127.0.0.1:11434/api/generate",
                json={"model": model_name, "prompt": prompt, "stream": False},
            )
            if gen_resp.status_code == 200:
                text = (gen_resp.json().get("response") or "").strip()
                if text:
                    return text
    except Exception:
        return None
    return None


async def answer_faq_question(
    question: str,
    mode: str = "beginner",
    use_local_llm: bool = True,
) -> dict[str, Any]:
    scored = [(item, _score_faq(question, item)) for item in FAQ_ITEMS]
    scored.sort(key=lambda pair: pair[1], reverse=True)
    top_matches = [(item, s) for item, s in scored[:3] if s > 0.5]

    if not top_matches:
        fallback_suggestions = [item.question for item in FAQ_ITEMS[:4]]
        return {
            "question": question,
            "answer": (
                "I couldn't find an exact match in the TrendNew FAQ knowledge base. "
                "Try asking about market data freshness, bonds/ETFs/stocks, Investment vs Trading Mode, "
                "technical indicators, or why Sign In is needed for Backtesting and Portfolio."
            ),
            "confidence": "low",
            "engine": "local_faq_nlp",
            "mode": mode,
            "matched_faqs": [],
            "suggested_questions": fallback_suggestions,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    best_item, best_score = top_matches[0]
    confidence = "high" if best_score >= 4.0 else "medium"
    engine = "local_faq_nlp"

    answer_text = best_item.pro_answer if mode == "pro" else best_item.beginner_answer
    if use_local_llm:
        ollama_text = await _try_ollama_answer(question, top_matches, mode)
        if ollama_text:
            answer_text = ollama_text
            engine = "local_ollama"

    matched_payload = [
        {
            "id": item.id,
            "category": item.category,
            "question": item.question,
            "answer": item.pro_answer if mode == "pro" else item.beginner_answer,
            "related_nav": item.related_nav,
            "related_label": item.related_label,
            "score": score,
        }
        for item, score in top_matches
    ]

    matched_ids = {item.id for item, _ in top_matches}
    suggestions = [item.question for item in FAQ_ITEMS if item.id not in matched_ids][:3]

    return {
        "question": question,
        "answer": answer_text,
        "confidence": confidence,
        "engine": engine,
        "mode": mode,
        "matched_faqs": matched_payload,
        "suggested_questions": suggestions,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
