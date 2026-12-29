"""python -m src <entry> [args] — run a bundled entry with no install, so no
virtualenv is ever written into the ephemeral plugin cache."""

import sys

from . import docent, main

ENTRIES = {
    "stop": main.stop,
    "heartbeat-arm": main.heartbeat_arm,
    "heartbeat-fire": main.heartbeat_fire,
    "resumed": main.resumed,
    "reanchor": main.reanchor,
    "remember": main.remember,
    "compact-note": main.compact_note,
    "post-tool-batch": main.post_tool_batch,
    "prepare-command": main.prepare_command,
    "rebalance-command": main.rebalance_command,
    "amend-anchor": main.amend_anchor,
    "compact-at-rest": main.compact_at_rest,
    "end": main.end,
    "guard": main.guard,
    "launch": main.launch,
    "off-command": main.off_command,
    "on-command": main.on_command,
    "docent": docent.resolve,
}

sys.argv = sys.argv[1:]
ENTRIES[sys.argv[0]]()
