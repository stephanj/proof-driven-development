#!/usr/bin/env bash
# Runs the Python and the Java version of the checks and fails if either fails or if they disagree.
# Arguments go to both experiment runners, for example --require-formal.
set -euo pipefail
cd "$(dirname "$0")/.."
results="$(mktemp -d)"
trap 'rm -rf "$results"' EXIT
python3 scripts/check-freeze.py
java scripts/java/CheckFreeze.java
status=0
python3 scripts/experiments.py "$@" | tee "$results/python.log" || status=1
java scripts/java/Experiments.java "$@" > "$results/java.log" || status=1
diff <(grep expected= "$results/python.log") <(grep expected= "$results/java.log") \
    || { echo "The Python and Java checks disagree" >&2; exit 1; }
if [ "$status" -eq 0 ]; then
    echo "PASS: the Python and Java checks agree"
fi
exit "$status"
