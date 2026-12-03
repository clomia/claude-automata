import pytest

from claude_automata import cli


@pytest.fixture(autouse=True)
def convergence_record(tmp_path_factory, monkeypatch):
    """init's record of a convergence stays out of the machine's real one, and
    no test asks the machine's own claude for its version."""
    record = tmp_path_factory.mktemp("share") / "converged.json"
    monkeypatch.setattr(cli, "CONVERGED", record)
    monkeypatch.setattr(cli.plugins, "ensure_claude", lambda: None)
    return record
