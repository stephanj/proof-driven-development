#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v lean >/dev/null || { echo "Lean is required" >&2; exit 2; }
# check-axioms.py rejects sorry, unapproved axioms and missing theorems.
# check-freeze.py separately rejects changed theorem statements.
lean verification/TicketCapacity.lean | python3 scripts/check-axioms.py
