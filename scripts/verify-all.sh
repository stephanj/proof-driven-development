#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in java mvn lean openjml; do
    command -v "$tool" >/dev/null || { echo "Required tool missing: $tool" >&2; exit 2; }
done
python3 scripts/check-freeze.py
./scripts/quick-check.sh
mvn -B clean verify
mvn -B org.pitest:pitest-maven:mutationCoverage
./scripts/verify-lean.sh
./scripts/verify-oracle.sh
./scripts/verify-jml.sh
echo "All configured gates completed; review reports and proof assumptions before release."
