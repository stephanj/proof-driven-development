"""Portable, deterministic input for the Python and dependency-free Java reviewers."""
import csv
import hashlib
import json
from pathlib import Path
import re
import runpy

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "docs/SPEC.md"
FREEZE = ROOT / "scripts/check-freeze.py"
JAVA = ROOT / "src/main/java"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def review_inputs():
    # Keep the frozen checker's JML normalization and attachment points.
    contracts = runpy.run_path(str(FREEZE))["jml_contracts"]
    errors, jml = [], {}
    for path in sorted(JAVA.rglob("*.java")):
        annotations = contracts(path, errors)
        if annotations:
            jml[path.relative_to(ROOT).as_posix()] = annotations
    if errors or not jml or any(ROOT.rglob("*.jml")):
        raise ValueError(f"unusable JML inputs: {errors}")
    specs, context = {}, []
    for line in SPEC.read_text().splitlines():
        match = re.match(r"^\|\s*(REQ-\d+)\s*\|", line)
        if match:
            key = match[1]
            if key in specs:
                raise ValueError(f"duplicate requirement {key}")
            specs[key] = line
        else:
            context.append(line)
    return specs, context, jml


def write_snapshot(folder, rows, trace, metadata):
    specs, context, jml = review_inputs()
    records = []

    def add(*parts):
        if any(not x or any(c in x for c in "\t\r\n") for x in parts):
            raise ValueError("invalid snapshot field")
        records.append("\t".join(parts))

    add("PDD1", metadata["pin"], metadata["lean"], metadata["commit"],
        "dirty" if metadata["dirty"] else "clean")
    for row in sorted(rows, key=lambda x: x["name"]):
        deps = sorted(set(row["type"] + row["body"]))
        role = "library" if not row["model"] else row["kind"]
        add("node", row["name"], role, digest(row), *deps)
    with trace.open(newline="") as src:
        for record in csv.DictReader(src):
            req = record["requirement_id"]
            roots = record["lean_theorem"].split(";")
            add("requirement", req, digest([specs.pop(req), context, record]),
                *([] if roots == ["NOT_PROVED"] else roots))
            # The CSV maps labels, not individual JML clauses. Conservatively review
            # every contract-backed requirement when any source contract changes.
            if record["java_jml_contract"] != "NOT_PROVED":
                add("contract", req, digest([record["java_jml_contract"], jml]))
    if specs:
        raise ValueError(f"unmapped requirements: {sorted(specs)}")
    payload = ("\n".join(records) + "\n").encode()
    (folder / "impact.tsv").write_bytes(payload + b"sha256\t" +
                                         hashlib.sha256(payload).hexdigest().encode() + b"\n")
