"""Run a bundled entry from source: nothing is written into the plugin cache."""

import sys

from . import updater

ENTRIES = {
    "update-check": updater.check_for_update,
    "update-command": updater.update_command,
}

sys.argv = sys.argv[1:]
ENTRIES[sys.argv[0]]()
