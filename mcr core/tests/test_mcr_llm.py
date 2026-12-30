import mcr_llm


def test_extract_json_block_variants():
    assert mcr_llm.extract_json_block('{"status": "ok", "count": 3}') == {"status": "ok", "count": 3}
    fenced = "Here you go:\n```json\n{\"items\": [1, 2]}\n```\nDone."
    assert mcr_llm.extract_json_block(fenced) == {"items": [1, 2]}
    wrapped = 'Result -> [{"id": 1}, {"id": 2}] trailing text'
    assert mcr_llm.extract_json_block(wrapped) == [{"id": 1}, {"id": 2}]
    assert mcr_llm.extract_json_block("not json at all") is None
    assert mcr_llm.extract_json_block("") is None


def test_estimate_cost_precision():
    cost = mcr_llm.estimate_cost("qwen/qwen3.8-27b", 1_000_000, 1_000_000)
    assert abs(cost - 0.60) < 1e-9
    small = mcr_llm.estimate_cost("openai/gpt-oss-20b", 1000, 500)
    assert small > 0.0
    fallback = mcr_llm.estimate_cost("unknown-model", 1_000_000, 0)
    assert abs(fallback - 0.08) < 1e-9


def test_circuit_breaker_blocks_when_budget_low():
    client = mcr_llm.BudgetedGroqClient()
    res = client.complete_json(
        system_prompt="Return JSON",
        user_prompt="Hello",
        budget_remaining=150,
    )
    assert res["ok"] is False
    assert "budget" in res["error"].lower()
    assert res["prompt_tokens"] == 0


def test_missing_api_key_returns_graceful_error(monkeypatch):
    monkeypatch.setattr(mcr_llm, "load_groq_key", lambda: "")
    client = mcr_llm.BudgetedGroqClient()
    assert client.configured is False
    res = client.complete_json(
        system_prompt="Return JSON",
        user_prompt="Hello",
        budget_remaining=5000,
    )
    assert res["ok"] is False
    assert "GROQ_API_KEY" in res["error"]
