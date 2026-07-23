from types import SimpleNamespace

from plugins.memory.secondbrain.cli import cmd_brain


def test_brain_init_creates_tree(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    cmd_brain(SimpleNamespace(brain_command="init"))

    out = capsys.readouterr().out
    assert "Second brain initialized" in out
    assert (tmp_path / "memories" / "l1" / "MEMORY.md").exists()


def test_brain_search_prints_results(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    cmd_brain(SimpleNamespace(brain_command="init"))
    cmd_brain(SimpleNamespace(brain_command="search", query="nothing"))

    out = capsys.readouterr().out
    assert "No second-brain matches" in out


def test_brain_proposals_approve_and_reject(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr("plugins.memory.secondbrain.cli.get_hermes_home", lambda: tmp_path)
    cmd_brain(SimpleNamespace(brain_command="init"))

    proposal_dir = tmp_path / "memories" / "l3" / "core" / "_proposals"
    first = proposal_dir / "core-abc.md"
    second = proposal_dir / "core-def.md"
    first.write_text("# Core Memory Proposal\n\nUse automatic memory.\n", encoding="utf-8")
    second.write_text("# Core Memory Proposal\n\nReject this.\n", encoding="utf-8")

    cmd_brain(SimpleNamespace(brain_command="proposals"))
    cmd_brain(SimpleNamespace(brain_command="approve", proposal="core-abc"))
    cmd_brain(SimpleNamespace(brain_command="reject", proposal="core-def"))

    out = capsys.readouterr().out
    assert "core-abc" in out
    assert "Approved core proposal" in out
    assert "Rejected core proposal" in out
    assert (tmp_path / "memories" / "l3" / "core" / "core-abc.md").exists()
    assert not first.exists()
    assert not second.exists()
