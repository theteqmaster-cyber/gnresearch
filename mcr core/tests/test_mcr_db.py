from mcr_db import FOUNDING_AGENTS, McrDatabase, now_iso, today_key


def test_schema_and_founding_agents_seeded(tmp_db: McrDatabase):
    agents = tmp_db.list_agents()
    assert len(agents) == len(FOUNDING_AGENTS)
    ids = {a["id"] for a in agents}
    for expected in ("overseer", "auditor", "reserve", "chronos", "sleeve", "hunter"):
        assert expected in ids
    assert len(today_key()) == 10
    assert "T" in now_iso()


def test_settings_roundtrip(tmp_db: McrDatabase):
    tmp_db.set_setting("global_daily_token_cap", "55000")
    assert tmp_db.get_setting("global_daily_token_cap") == "55000"
    assert tmp_db.get_setting("missing_key", "fallback") == "fallback"


def test_proposal_lifecycle_and_deduplication(tmp_db: McrDatabase):
    run_id = tmp_db.start_run("sleeve", "manual", "normal")
    pid1 = tmp_db.create_proposal(
        dedup_key="sleeve:track:42",
        run_id=run_id,
        agent_id="sleeve",
        target_app="mspot",
        action_type="update_category",
        title="Classify track #42 as Amapiano",
        summary="Deterministic genre match",
        confidence=0.91,
        verify_note="High confidence",
        risk_level="low",
        before={"category": "other"},
        after={"category": "amapiano"},
        payload={"track_id": 42, "category": "amapiano"},
    )
    assert pid1 is not None

    # Duplicate pending dedup_key must be suppressed cleanly
    pid_dup = tmp_db.create_proposal(
        dedup_key="sleeve:track:42",
        run_id=run_id,
        agent_id="sleeve",
        target_app="mspot",
        action_type="update_category",
        title="Duplicate",
        summary="Should skip",
        confidence=0.9,
        verify_note="",
        risk_level="low",
        before={},
        after={},
        payload={},
    )
    assert pid_dup is None
    assert tmp_db.count_pending("sleeve") == 1

    tmp_db.mark_proposal(
        pid1,
        "approved",
        decision_note="Verified",
        rollback={"track_id": 42, "old_category": "other"},
        applied=True,
    )
    prop = tmp_db.get_proposal(pid1)
    assert prop is not None
    assert prop["status"] == "approved"
    assert prop["rollback"]["old_category"] == "other"
    assert tmp_db.count_pending("sleeve") == 0


def test_runs_and_daily_token_summary(tmp_db: McrDatabase):
    run_id = tmp_db.start_run("reserve", "manual", "offline")
    tmp_db.finish_run(
        run_id,
        status="ok",
        apps_read=["okum"],
        items_scanned=15,
        proposals_created=2,
        model="qwen/qwen3.8-27b",
        prompt_tokens=600,
        completion_tokens=250,
        est_cost_usd=0.0002,
        latency_ms=420,
        summary="Scanned 15 notes",
        trace=[{"step": "scan", "ok": True}],
    )
    runs = tmp_db.list_runs(agent_id="reserve")
    assert len(runs) == 1
    assert runs[0]["items_scanned"] == 15
    summary = tmp_db.token_summary_today()
    assert summary["tokens_today"] == 850


def test_flag_notes_and_metrics(tmp_db: McrDatabase):
    run_id = tmp_db.start_run("hunter", "manual", "normal")
    pid = tmp_db.create_proposal(
        dedup_key="hunter:song:abc",
        run_id=run_id,
        agent_id="hunter",
        target_app="mspot",
        action_type="song_resolve",
        title="Resolve test song",
        summary="Found match",
        confidence=0.88,
        verify_note="",
        risk_level="low",
        before={},
        after={"title": "Test Song"},
        payload={},
    )
    assert pid is not None
    flag = tmp_db.create_flag(
        proposal_id=pid,
        flag_type="yellow",
        comment="Check bitrate before approving",
        outcome="flagged_only",
    )
    assert flag is not None
    flags = tmp_db.list_flags(status="open", agent_id="hunter")
    assert len(flags) == 1
    assert flags[0]["flag_type"] == "yellow"

    metrics = tmp_db.flag_metrics()
    assert metrics["open_totals"]["yellow"] == 1
    assert metrics["open_totals"]["total"] >= 1
    cleared = tmp_db.clear_flags(agent_id="hunter")
    assert cleared >= 1
    assert tmp_db.list_flags(status="open", agent_id="hunter") == []


def test_executive_notices_and_anime_watchlist(tmp_db: McrDatabase):
    nid = tmp_db.create_executive_notice(
        dedup_key="overseer:test:1",
        agent_id="overseer",
        severity="info",
        title="Fleet healthy",
        body="All specialists operating within budgets.",
        related_agent="sleeve",
    )
    assert nid is not None
    notices = tmp_db.list_executive_notices()
    assert any(n["id"] == nid for n in notices)

    watch = tmp_db.add_anime_watch("Frieren Beyond Journey's End", notes="Season 1")
    assert watch["id"]
    listed = tmp_db.list_anime_watchlist()
    assert any(w["id"] == watch["id"] for w in listed)
    tmp_db.delete_anime_watch(watch["id"])
    assert not any(w["id"] == watch["id"] for w in tmp_db.list_anime_watchlist())
