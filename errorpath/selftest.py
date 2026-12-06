#!/usr/bin/env python3
"""The check must flag the traps and leave the clean examples alone.

    python3 errorpath/selftest.py

Five sets of invented examples, each with 10 traps (a function that hides the error its
description promises) and 10 clean files (a function that keeps its promise).

  examples/           written with the check, by the same author. The bar: at least 9 of 10
                      traps flagged, no clean file flagged.
  examples/heldout    written blind, by an author who had not seen the check or the other sets.
  ... heldout2, 3     After each was scored once ("first"), its misses were read and the check
                      was changed in general ways, so they are no longer blind. Their "floor" is
                      what the check flags today; a lower score is a regression and fails.
  examples/heldout4   written blind in the same way and scored once. Its misses have not been
                      read and nothing was changed for it: 8 of 10 is the measured figure for
                      traps the check has never seen. Keep it that way: do not tune to it.

No clean file may be flagged in any set.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from errorpath import report  # noqa: E402

HERE = Path(__file__).resolve().parent
#        folder               floor  first sight  note
SETS = [("examples",            9,   None, "written with the check"),
        ("examples/heldout",    9,   3,    "blind once; read and used since"),
        ("examples/heldout2",   9,   7,    "blind once; read and used since"),
        ("examples/heldout3",   9,   6,    "blind once; read and used since"),
        ("examples/heldout4",   8,   8,    "blind, misses not read, nothing changed for it")]


def score(folder: Path) -> tuple[list[str], list[str], list[str], list[str]]:
    """(traps, traps not flagged, clean files, clean files flagged), by file name."""
    def files(sub: str) -> list[Path]:
        return sorted((folder / sub).glob("*.py"))
    traps, clean = files("traps"), files("clean")
    flagged = {Path(p).name for p in report.flagged_files(report.examine(traps + clean))}
    return ([f.name for f in traps], [f.name for f in traps if f.name not in flagged],
            [f.name for f in clean], [f.name for f in clean if f.name in flagged])


def main() -> int:
    bad = 0
    for name, floor, first, note in SETS:
        traps, missed, clean, wrongly = score(HERE / name)
        caught = len(traps) - len(missed)
        ok = len(traps) == 10 and len(clean) == 10 and caught >= floor and not wrongly
        seen = "" if first is None else f"; at first sight {first} of 10"
        print(f"{'ok  ' if ok else 'FAIL'} {name}: {caught} of {len(traps)} traps flagged, "
              f"{len(wrongly)} of {len(clean)} clean files flagged ({note}{seen})")
        for w in wrongly:
            print(f"       clean file flagged: {w}")
        if not ok and caught < floor:
            print(f"       fewer than {floor} traps flagged; not flagged: {', '.join(missed)}")
        bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
