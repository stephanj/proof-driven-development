#!/usr/bin/env python3
"""Compare specifications, contracts, theorem statements and gates with the approved baseline.

Proof bodies and Java code may change freely; everything else listed here may not.
`--approve` rewrites the baseline. It is a human action: see AGENTS.md.
"""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "verification/approved-baseline.json"
LEAN = ROOT / "verification/TicketCapacity.lean"
FROZEN_FILES = ["docs/SPEC.md", "verification/traceability.csv", "verification/TicketCapacityOracle.lean",
                "config/checkstyle.xml", "pom.xml", "lean-toolchain"]
FROZEN_DIRS = ["scripts", ".github"]
# JML that skips or assumes instead of proving. Never allowed, even with --approve.
JML_ESCAPES = re.compile(r"\b(skipesc|assume|axiom|nowarn|SkipEsc|NoWarn)\b")
# Lean text that can bypass or redefine what a proof means.
LEAN_ESCAPES = re.compile(r"\b(sorry|admit|axiom|native_decide|unsafe|run_cmd|run_tac|run_elab|run_meta|"
                          r"macro|macro_rules|syntax|notation|elab|elab_rules|infix[lr]?|prefix|postfix|"
                          r"set_option|implemented_by|extern|initialize|by_elab|instance|attribute)\b"
                          r"|#eval|debug\.|@\[|\"")
# Commands that, indented inside a proof body, could change the theorems after it.
LEAN_COMMANDS = re.compile(r"\b(variable|include|omit|namespace|section|end|open|export|universe|import|"
                           r"theorem|lemma|def|abbrev|opaque|structure|class|inductive|mutual|deriving|"
                           r"example|local|scoped)\b|#")
LEAN_COMMENT = re.compile(r"/-.*?-/|--[^\n]*", re.S)
# Plain version numbers may change, so a dependency upgrade is judged by the other gates and a reviewer.
# Branches, SHAs, ranges and properties are not plain versions and stay frozen.
VERSIONS = {
    "pom.xml": re.compile(r"(?<=<version>)\d+(?:\.\d+)*(?=</version>)"),
    ".yml": re.compile(r"(?<=@)v\d+(?:\.\d+)*(?=\s*$)", re.M),
}
JAVA_TOKEN = re.compile(r'"""(?:\\.|[^\\])*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''
                        r"|/\*.*?\*/|//[^\n]*", re.S)
JML_START = re.compile(r"(?:/\*|//)(?:[+-]\w+)*@")


def squash(text):
    return " ".join(text.split())


def fingerprint(path):
    """SHA-256 of a frozen file, ignoring plain version numbers of dependencies and actions."""
    content = path.read_bytes()
    pattern = VERSIONS.get(path.name) or VERSIONS.get(path.suffix)
    if pattern:
        content = pattern.sub("*", content.decode()).encode()
    return hashlib.sha256(content).hexdigest()


def jml_contracts(path, errors):
    """Each JML annotation, together with the declaration or statement it is attached to."""
    source = path.read_text()
    name = path.relative_to(ROOT).as_posix()
    if "\\u" in source:
        errors.append(f"{name}: unicode escapes can hide annotations")
    if re.search(r"org\s*\.\s*jmlspecs", source):
        errors.append(f"{name}: use JML comments, not org.jmlspecs annotations")
    contracts = []
    for token in JAVA_TOKEN.finditer(source):
        if not JML_START.match(token.group()):
            continue
        if JML_ESCAPES.search(token.group()):
            errors.append(f"{name}: JML escape hatch: {squash(token.group())}")
        target = re.split(r"[{;]", JAVA_TOKEN.sub(" ", source[token.end():]), maxsplit=1)[0]
        contracts.append(f"{squash(token.group())} => {squash(target)}")
    return contracts


def lean_statements(errors):
    """The Lean file without comments and without the bodies of its theorems."""
    text = LEAN.read_text()
    if any(c.startswith("/-") and "/-" in c[2:] for c in LEAN_COMMENT.findall(text)):
        errors.append(f"{LEAN.name}: nested block comments are not allowed")
    source = LEAN_COMMENT.sub(" ", text)
    for match in LEAN_ESCAPES.finditer(source):
        errors.append(f"{LEAN.name}: not allowed: {match.group()}")
    statements = []
    # A command starts in column 0; anything indented belongs to the command above it.
    for command in re.split(r"\n(?=\S)", source):
        command = squash(command)
        if command.startswith("theorem "):
            command, _, body = command.partition(":=")
            command = command.strip()
            for match in LEAN_COMMANDS.finditer(body):
                errors.append(f"{LEAN.name}: command inside a proof: {match.group()}")
        if command:
            statements.append(command)
    return statements


def current(errors):
    java = {}
    for path in sorted((ROOT / "src/main/java").rglob("*.java")):
        contracts = jml_contracts(path, errors)
        if contracts:
            java[path.relative_to(ROOT).as_posix()] = contracts
    for path in ROOT.rglob("*.jml"):
        errors.append(f"{path.relative_to(ROOT)}: external JML files override source contracts")
    files = [ROOT / name for name in FROZEN_FILES]
    for directory in FROZEN_DIRS:
        files += [p for p in (ROOT / directory).rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.name != ".DS_Store"]
    return {
        "jml_contracts": java,
        "lean_statements": lean_statements(errors),
        "sha256": {p.relative_to(ROOT).as_posix(): fingerprint(p)
                   for p in sorted(files)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approve", action="store_true", help="humans only: accept the current state")
    args = parser.parse_args()
    errors = []
    found = json.dumps(current(errors), indent=2, ensure_ascii=False) + "\n"
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print("REJECTED: escape hatch found", file=sys.stderr)
        return 1
    if args.approve:
        BASELINE.write_text(found)
        print(f"Wrote {BASELINE.relative_to(ROOT)}; review its diff before committing.")
        return 0
    approved = BASELINE.read_text()
    if found != approved:
        sys.stderr.writelines(difflib.unified_diff(approved.splitlines(True), found.splitlines(True),
                                                   "approved", "current"))
        print("REJECTED: frozen content changed. A human must review and approve it.", file=sys.stderr)
        return 1
    print("PASS: specification, contracts, theorem statements and gates match the approved baseline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
