#!/usr/bin/env python3
"""Read `#print axioms` output on stdin; require every traced theorem to use only allowed axioms."""
import csv
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"propext", "Quot.sound", "Classical.choice"}


def main():
    output = sys.stdin.read()
    print(output, end="")
    used = {name: set() for name in re.findall(r"^'([^']+)' does not depend on any axioms", output, re.M)}
    for name, axioms in re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]", output, re.M):
        used.setdefault(name, set()).update(a.strip() for a in axioms.split(","))
    with open(ROOT / "verification/traceability.csv", newline="") as file:
        required = {name for row in csv.DictReader(file)
                    for name in row["lean_theorem"].split(";")} - {"NOT_PROVED"}
    problems = [f"No axiom report for required theorem {name}" for name in sorted(required - used.keys())]
    problems += [f"{name} uses unapproved axioms: {', '.join(sorted(axioms - ALLOWED))}"
                 for name, axioms in sorted(used.items()) if axioms - ALLOWED]
    for problem in problems:
        print(f"REJECTED: {problem}", file=sys.stderr)
    return int(bool(problems) or not required)


if __name__ == "__main__":
    raise SystemExit(main())
