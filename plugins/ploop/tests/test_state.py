from src.state import Workspace


def test_a_launch_clears_the_marks_and_nothing_the_agent_keeps(tmp_path):
    """The memory is the agent's, what it queued for promotion included; another
    session's marks are not this one's."""
    ws = Workspace(data_dir=tmp_path, session_id="s1")
    ws.memory_path.mkdir()
    marks = (
        ws.asked_path,
        ws.compact_path,
        ws.amended_path,
        ws.briefed_path("main"),
        ws.compacting_path("a1"),
    )
    kept = (
        ws.anchor_path,
        ws.active_path,
        ws.log_path,
        ws.candidates_path,
        Workspace(data_dir=tmp_path, session_id="s2").briefed_path("main"),
    )
    for path in (*marks, *kept):
        path.touch()
    ws.clear_marks()
    assert not any(path.exists() for path in marks)
    assert all(path.exists() for path in kept)
