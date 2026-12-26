#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v lean >/dev/null || { echo "Lean is required" >&2; exit 2; }
# Illustrative source guard; transitive dependencies also need separate axiom review.
if grep -nE '\b(sorry|admit|axiom)\b' verification/TicketCapacity.lean; then
    echo "Unapproved proof placeholder / axiom" >&2
    exit 1
fi
lean verification/TicketCapacity.lean
