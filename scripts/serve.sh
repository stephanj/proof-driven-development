#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT
if command -v javac >/dev/null; then
    compiler=(javac --release 27)
else
    compiler=(java -m jdk.compiler/com.sun.tools.javac.Main -source 27 -target 27)
fi
find src/main/java -name '*.java' -print > "$build/sources"
"${compiler[@]}" -encoding UTF-8 -Xlint:all -Werror -d "$build" @"$build/sources"
java -cp "$build" be.devoxx.pdd.http.Main "${1:-2700}" "${2:-8080}"
