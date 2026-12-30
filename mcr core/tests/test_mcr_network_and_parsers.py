import urllib.request

import mcr_agents
import mcr_llm
import mcr_network


def test_network_gate_offline_fallback(monkeypatch):
    def fail_urlopen(*args, **kwargs):
        raise OSError("network unreachable")

    monkeypatch.setattr(urllib.request, "urlopen", fail_urlopen)
    gate = mcr_network.NetworkSpeedGate()
    snap = gate.probe(force=True)
    assert snap["tier"] == "offline"
    assert snap["mbps"] == 0.0
    assert gate.tier_meets("offline") is True
    assert gate.tier_meets("normal") is False
    assert gate.tier_meets("fast") is False


def test_clean_song_title_strips_youtube_ids_and_junk():
    raw = "04. Winky D - Ijipita (Official Music Video) [dQw4w9WgXcQ] (128k).mp3"
    cleaned = mcr_agents._clean_song_title(raw)
    assert "dQw4w9WgXcQ" not in cleaned
    assert "Official Music Video" not in cleaned
    assert not cleaned.endswith(".mp3")
    assert "Winky D" in cleaned and "Ijipita" in cleaned

    stripped = mcr_agents._clean_song_title("Artist - Track ft. Guest Star", strip_feat=True)
    assert "Guest Star" not in stripped


def test_similarity_and_date_parsers():
    assert mcr_agents._sim("Zwanane Focus Room", "zwanane focus") >= 0.90
    assert mcr_agents._sim("", "anything") == 0.0
    assert mcr_agents._parse_iso_or_ms_date("2026-12-30T10:15:00Z") == "2026-12-30"
    assert mcr_agents._parse_iso_or_ms_date(1767052800000) == "2025-12-30"
    assert mcr_agents._parse_iso_or_ms_date("") == ""

    dates = mcr_agents._extract_dates_regex(
        "SCS2211 test on 2026-11-18, project demo Dec 4, 2026, and presentation 15 Jan 2027"
    )
    assert "2026-11-18" in dates
    assert "2026-12-04" in dates
    assert "2027-01-15" in dates


def test_runner_remaining_budget_respects_agent_and_global_caps(tmp_db):
    runner = mcr_agents.McrAgentRunner(tmp_db, mcr_llm.BudgetedGroqClient(), mcr_network.NetworkSpeedGate())
    agent = tmp_db.get_agent("overseer")
    assert agent is not None
    rem = runner._remaining_budget(agent)
    assert 0 < rem <= agent["daily_token_cap"]
