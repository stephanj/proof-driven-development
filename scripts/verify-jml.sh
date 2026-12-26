#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v openjml >/dev/null || { echo "OpenJML is required" >&2; exit 2; }
# Feasibility checking rejects contradictory preconditions, which would make every proof vacuous.
openjml --esc --check-feasibility=all -cp src/main/java \
    src/main/java/be/devoxx/pdd/domain/TicketPolicy.java \
    src/main/java/be/devoxx/pdd/application/TicketInventory.java
