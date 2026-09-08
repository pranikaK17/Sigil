"""
Just the quantum hardware results. Nothing else.

    venv/bin/python scripts/qpu.py

scripts/present.py walks all twelve screens of the whole result set. This
prints only the three that concern the real quantum processor -- the circuit
validation, the 83 scored patients, and IBM's own confirmation of the jobs --
and exits. No paging, no Enter, no
scrolling past the scoreboard to reach them.

Use this when someone asks "did you actually run on quantum hardware" and the
answer needs to be on screen in one command.

The screens themselves are imported from present.py rather than copied, so the
two commands can never disagree about a number. Everything is read from
artifacts/ at print time; nothing here is hard-coded.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import present


def main() -> None:
    screens = [present.screen_hardware, present.screen_hardware_score,
               present.screen_provenance]
    for i, screen in enumerate(screens, 1):
        screen(i, len(screens))
        print()


if __name__ == "__main__":
    main()
