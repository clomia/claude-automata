"""Run a bundled entry from source: nothing is written into the plugin cache."""

import sys

from . import bootstrap, guard

ENTRIES = {
    "bootstrap": bootstrap.main,
    "arm": guard.arm,
    "guard": guard.guard,
}

sys.argv = sys.argv[1:]
sys.exit(ENTRIES[sys.argv[0]]())
