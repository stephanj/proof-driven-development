#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
command -v openjml >/dev/null || { echo "OpenJML is required" >&2; exit 2; }
openjml --esc src/main/java/be/devoxx/pdd/domain/TicketPolicy.java
