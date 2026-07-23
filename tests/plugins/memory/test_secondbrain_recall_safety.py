from plugins.memory.secondbrain import SecondBrainMemoryProvider


def test_system_prompt_block_stays_empty(tmp_path):
    provider = SecondBrainMemoryProvider()
    provider.initialize("s1", hermes_home=str(tmp_path))

    assert provider.system_prompt_block() == ""


def test_prefetch_respects_configured_char_limit(tmp_path):
    provider = SecondBrainMemoryProvider({"recall_char_limit": "500", "recall_top_k": "20"})
    provider.initialize("s1", hermes_home=str(tmp_path))
    for i in range(20):
        provider.sync_turn(f"wiki core second brain memory item {i}", "ack")
    provider._index.rebuild()

    text = provider.prefetch("wiki core second brain")

    assert len(text) <= 500
    assert text.startswith("## Second Brain Context")
