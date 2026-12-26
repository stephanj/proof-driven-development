#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in java lean; do
    command -v "$tool" >/dev/null || { echo "Required tool missing: $tool" >&2; exit 2; }
done
build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT
if command -v javac >/dev/null; then
    compiler=(javac --release 27)
else
    compiler=(java -m jdk.compiler/com.sun.tools.javac.Main -source 27 -target 27)
fi
find src/main/java src/offline/java -name '*.java' -print > "$build/sources"
"${compiler[@]}" -encoding UTF-8 -Xlint:all -Werror -d "$build" @"$build/sources"
lean -o "$build/TicketCapacity.olean" verification/TicketCapacity.lean >/dev/null
java -cp "$build" be.devoxx.pdd.Checks --oracle \
    | LEAN_PATH="$(lean --print-libdir):$build${LEAN_PATH:+:$LEAN_PATH}" \
      lean --run verification/TicketCapacityOracle.lean
