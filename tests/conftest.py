import pytest

from claude_automata import cli


@pytest.fixture(autouse=True)
def convergence_record(tmp_path_factory, monkeypatch):
    """init's record of a convergence stays out of the machine's real one."""
    record = tmp_path_factory.mktemp("share") / "converged.json"
    monkeypatch.setattr(cli, "CONVERGED", record)
    return record
