from plugins.memory.secondbrain.promotion import L3PromotionPolicy
from plugins.memory.secondbrain.store import SecondBrainStore


def test_long_user_input_promotes_to_l3_raw(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    policy = L3PromotionPolicy(store, raw_char_threshold=80, output_char_threshold=120)

    result = policy.promote_turn(
        user_content="This is long source material pasted by the user. " * 8,
        assistant_content="Received.",
        session_id="s1",
        event_id="evt-raw",
    )

    assert result["raw_paths"]
    raw_path = tmp_path / "memories" / result["raw_paths"][0]
    text = raw_path.read_text(encoding="utf-8")
    assert "Source: sync_turn" in text
    assert "long source material" in text


def test_substantial_assistant_output_promotes_to_l3_outputs(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    policy = L3PromotionPolicy(store, raw_char_threshold=500, output_char_threshold=80)

    result = policy.promote_turn(
        user_content="Help me draft a plan",
        assistant_content="## Plan\n\nThis is a reusable long plan. " * 8,
        session_id="s1",
        event_id="evt-output",
    )

    assert result["output_paths"]
    output_path = tmp_path / "memories" / result["output_paths"][0]
    assert "Assistant Output" in output_path.read_text(encoding="utf-8")


def test_short_chat_does_not_promote_to_l3(tmp_path):
    store = SecondBrainStore(tmp_path)
    store.init_tree()
    policy = L3PromotionPolicy(store, raw_char_threshold=80, output_char_threshold=80)

    result = policy.promote_turn("hi", "hello", session_id="s1", event_id="evt-short")

    assert result == {"raw_paths": [], "output_paths": []}
