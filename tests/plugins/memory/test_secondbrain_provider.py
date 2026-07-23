from plugins.memory.secondbrain import SecondBrainMemoryProvider


def test_provider_is_local_available_and_toolless(tmp_path):
    provider = SecondBrainMemoryProvider({"enabled": "true"})
    provider.initialize("sess-1", hermes_home=str(tmp_path), platform="cli")

    assert provider.name == "secondbrain"
    assert provider.is_available()
    assert provider.get_tool_schemas() == []
    assert provider.system_prompt_block() == ""


def test_sync_turn_writes_l2_history_and_trace(tmp_path):
    provider = SecondBrainMemoryProvider({"auto_capture": "true"})
    provider.initialize("sess-1", hermes_home=str(tmp_path), platform="cli")

    provider.sync_turn(
        "I want automatic second brain memory", "Got it.", session_id="sess-1"
    )

    history = provider._store.read_jsonl("l2/history.jsonl")
    assert len(history) == 1
    assert history[0]["session_id"] == "sess-1"
    assert "automatic second brain" in history[0]["text"]

    trace = provider._store.read_jsonl("traces/write_trace.jsonl")
    assert trace[0]["event"] == "sync_turn"


def test_sync_turn_tracks_skill_usage_from_messages(tmp_path):
    provider = SecondBrainMemoryProvider({"auto_capture": "true"})
    provider.initialize("sess-1", hermes_home=str(tmp_path), platform="cli")

    provider.sync_turn(
        "Use the second brain skill.",
        "Done.",
        session_id="sess-1",
        messages=[
            {
                "role": "user",
                "content": '<skill name="second-brain">\nInstructions\n</skill>',
            },
            {
                "role": "user",
                "content": (
                    '[IMPORTANT: The user has invoked the "writing-plans" skill, '
                    "indicating they want you to follow its instructions.]"
                ),
            },
        ],
    )

    rows = provider._store.read_jsonl("skills/skill_log.jsonl")
    stats = provider._store.read_json("skills/skill_stats.json", {})
    assert {row["skill_name"] for row in rows} == {"second-brain", "writing-plans"}
    assert stats["second-brain"]["usage_count"] == 1
    assert stats["writing-plans"]["usage_count"] == 1


def test_prefetch_returns_bounded_context_with_reasons(tmp_path):
    provider = SecondBrainMemoryProvider({"recall_top_k": "2"})
    provider.initialize("sess-1", hermes_home=str(tmp_path), platform="cli")
    provider.sync_turn("Hermes second brain uses wiki and core layers", "Acknowledged.")
    provider._index.rebuild()

    text = provider.prefetch("How should wiki core memory work?", session_id="sess-1")

    assert "## Second Brain Context" in text
    assert "wiki" in text.lower()
    assert "Reason:" in text
    assert len(text) <= 4000


def test_prefetch_prefers_current_session_l2_context(tmp_path):
    provider = SecondBrainMemoryProvider({"recall_top_k": "5"})
    provider.initialize("sess-a", hermes_home=str(tmp_path), platform="cli")
    provider.sync_turn(
        "Hermes second brain wiki core alpha current session.",
        "Acknowledged.",
        session_id="sess-a",
    )
    provider.sync_turn(
        "Hermes second brain wiki core wiki core beta other session.",
        "Acknowledged.",
        session_id="sess-b",
    )

    text = provider.prefetch("How should wiki core second brain work?", session_id="sess-a")

    assert "alpha current session" in text
    assert "beta other session" not in text

    trace = provider._store.read_jsonl("traces/recall_trace.jsonl")[-1]
    assert trace["session_id"] == "sess-a"
    assert {item.get("session_id") for item in trace["results"]} == {"sess-a"}


def test_provider_promotes_long_material_to_l3(tmp_path):
    provider = SecondBrainMemoryProvider(
        {
            "auto_capture": "true",
            "raw_char_threshold": "80",
            "output_char_threshold": "80",
        }
    )
    provider.initialize("sess-1", hermes_home=str(tmp_path), platform="cli")

    provider.sync_turn(
        "This is long source material pasted by the user. " * 8,
        "## Plan\n\nThis is a reusable proposal. " * 8,
        session_id="sess-1",
    )

    raw = list((tmp_path / "memories" / "l3" / "raw").glob("*.md"))
    outputs = list((tmp_path / "memories" / "l3" / "outputs").glob("*.md"))
    assert raw
    assert outputs
