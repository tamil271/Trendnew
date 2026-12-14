from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_faq_topics_endpoint():
    resp = client.get("/api/v1/faq/topics?mode=beginner")
    assert resp.status_code == 200
    data = resp.json()
    assert data["engine"] == "local_faq_nlp"
    assert len(data["topics"]) >= 10
    assert any(t["id"] == "data_freshness" for t in data["topics"])


def test_faq_ask_matches_freshness_and_returns_local_engine():
    resp = client.post(
        "/api/v1/faq/ask",
        json={
            "question": "Why does some data say delayed or unavailable?",
            "mode": "beginner",
            "use_local_llm": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["engine"] == "local_faq_nlp"
    assert data["confidence"] in ("high", "medium")
    assert len(data["matched_faqs"]) >= 1
    assert data["matched_faqs"][0]["id"] == "data_freshness"
    assert "Unavailable" in data["answer"] or "Delayed" in data["answer"] or "delayed" in data["answer"].lower()


def test_faq_ask_pro_mode_investment_vs_trading():
    resp = client.post(
        "/api/v1/faq/ask",
        json={
            "question": "What is the difference between Investment Mode and Trading Mode?",
            "mode": "pro",
            "use_local_llm": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "pro"
    assert data["matched_faqs"][0]["id"] == "investment_vs_trading"
    assert "200-EMA" in data["answer"] or "RSI(14)" in data["answer"]


def test_faq_ask_unknown_question_graceful_fallback():
    resp = client.post(
        "/api/v1/faq/ask",
        json={
            "question": "xyzzy qwerty unknown gibberish",
            "mode": "beginner",
            "use_local_llm": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["confidence"] == "low"
    assert data["matched_faqs"] == []
    assert len(data["suggested_questions"]) > 0
