"""Generate review evidence for the reservation model from a fresh Lean build."""
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import duckdb
import impact_snapshot

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODEL = ROOT / "verification/TicketCapacity.lean"
TRACE = ROOT / "verification/traceability.csv"
EXPORTER = HERE / "export-proof-graph.lean"
CHECKER = ROOT / "scripts/check-axioms.py"
OUT = ROOT / "reports/proof-graph"


def run(*cmd, **kwargs):
    return subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.PIPE,
                          text=True, **kwargs).stdout


def requirements():
    with TRACE.open(newline="") as src:
        pairs = [(r["requirement_id"], name) for r in csv.DictReader(src)
                 for name in r["lean_theorem"].split(";") if name != "NOT_PROVED"]
    if not pairs or any(not name for _, name in pairs):
        raise ValueError("empty traceability mapping")
    return pairs


def check_graph(rows, roots, reports):
    nodes = {row["name"]: row for row in rows}
    if len(nodes) != len(rows):
        raise ValueError("duplicate declaration")
    for row in rows:
        for target in row["type"] + row["body"]:
            if target not in nodes:
                raise ValueError(f"unresolved dependency: {target}")
    by_root = {}
    for root in sorted(roots):
        if root not in nodes or nodes[root]["kind"] != "theorem":
            raise ValueError(f"unresolved theorem: {root}")
        pending, visited, axioms = [root], set(), set()
        while pending:
            name = pending.pop()
            if name in visited:
                continue
            visited.add(name)
            node = nodes[name]
            if node["kind"] == "axiom":
                axioms.add(name)
            else:
                pending.extend(node["type"] + node["body"])
        if reports.get(root) != axioms:
            raise ValueError(f"axiom mismatch for {root}: graph={axioms}, Lean={reports.get(root)}")
        by_root[root] = sorted(axioms)
    return by_root


def read_reports(log):
    reports = {n: set() for n in re.findall(r"^'([^']+)' does not depend on any axioms", log, re.M)}
    for name, items in re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]", log, re.M):
        reports.setdefault(name, set()).update(x.strip() for x in items.split(","))
    return reports


def render(folder, rows, pairs, axioms, metadata):
    data = folder / "declarations.json"
    data.write_text(json.dumps(sorted(rows, key=lambda r: r["name"]), ensure_ascii=False) + "\n")
    (folder / "metadata.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    with duckdb.connect(str(folder / "proof.duckdb")) as db:
        db.execute("""CREATE TEMP TABLE raw AS SELECT * FROM read_json(?,
                    columns={name:'VARCHAR',kind:'VARCHAR',model:'BOOLEAN',
                             type:'VARCHAR[]',body:'VARCHAR[]'})""", [str(data)])
        db.execute("CREATE TABLE declarations AS SELECT name,kind,model FROM raw")
        db.execute("""CREATE TABLE edges AS
            SELECT name AS src, unnest(type) AS dst, 'type' AS edge_kind FROM raw UNION ALL
            SELECT name, unnest(body), CASE kind WHEN 'inductive' THEN 'constructor'
                     WHEN 'theorem' THEN 'proof' ELSE 'value' END FROM raw""")
        db.execute("CREATE TABLE roots(requirement VARCHAR, theorem VARCHAR)")
        db.executemany("INSERT INTO roots VALUES (?, ?)", pairs)
        db.execute("CREATE TABLE axioms(theorem VARCHAR, axiom VARCHAR)")
        for root, values in axioms.items():
            for value in values:
                db.execute("INSERT INTO axioms VALUES (?, ?)", [root, value])
        db.execute("CREATE TABLE metadata AS SELECT ?::JSON AS provenance", [json.dumps(metadata)])
        # Render the project only. Suppress generated names and duplicate type/proof edges.
        local = {n for (n,) in db.execute("SELECT name FROM declarations WHERE model").fetchall()
                 if re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*", n)}
        labels = {n: [req for req, name in pairs if n == name] for n in local}
        lines = ['digraph G { rankdir=LR; node [shape=box, style="rounded,filled", fontname="Helvetica"];']
        for n in sorted(local):
            label = "\n".join([n, " ".join(labels[n])]).strip()
            color = "#c5e9ec" if labels[n] else "#ecf1f6"
            lines.append(f'{json.dumps(n)} [label={json.dumps(label)},fillcolor="{color}"];')
        for src, dst in db.execute("SELECT DISTINCT src,dst FROM edges ORDER BY 1,2").fetchall():
            if src in local and dst in local and src != dst:
                lines.append(f'"{src}" -> "{dst}";')
        lines.append("}")
        run("dot", "-Tsvg", "-o", str(folder / "model.svg"), input="\n".join(lines))


def main():
    # A failed export must never leave a previous comparison input in place.
    (OUT / "impact.tsv").unlink(missing_ok=True)
    pairs = requirements()
    pin = (ROOT / "lean-toolchain").read_text().strip()
    version = run("lean", "--version").strip()
    if not version.startswith("Lean (version " + pin.split(":v")[-1] + ","):
        raise ValueError(f"expected {pin}, got {version}")
    inputs = [MODEL, TRACE, EXPORTER, CHECKER, Path(__file__).resolve(), ROOT / "lean-toolchain"]
    inputs += [impact_snapshot.SPEC, impact_snapshot.FREEZE, Path(impact_snapshot.__file__),
               *sorted(impact_snapshot.JAVA.rglob("*.java"))]
    metadata = dict(commit=run("git", "rev-parse", "HEAD").strip(), pin=pin, lean=version,
                    dirty=bool(run("git", "status", "--porcelain", "--", *inputs)),
                    sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in inputs})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT.parent) as tmp:
        folder = Path(tmp)
        log = run("lean", "--root=verification", "-o", str(folder / "TicketCapacity.olean"), str(MODEL))
        run(sys.executable, str(CHECKER), input=log)
        reports = read_reports(log)
        roots = {n for _, n in pairs} | reports.keys()
        output = folder / "raw.json"
        env = dict(os.environ, LEAN_PATH=tmp, PDD_GRAPH_ROOTS=";".join(sorted(roots)),
                   PDD_GRAPH_OUT=str(output))
        run("lean", str(EXPORTER), env=env)
        rows = json.loads(output.read_text())
        axioms = check_graph(rows, roots, reports)
        render(folder, rows, pairs, axioms, metadata)
        impact_snapshot.write_snapshot(folder, rows, TRACE, metadata)
        OUT.mkdir(exist_ok=True)
        for name in ["declarations.json", "model.svg", "proof.duckdb", "metadata.json", "impact.tsv"]:
            (folder / name).replace(OUT / name)
        print(f"{len(rows)} declarations, {len(roots)} theorem axiom sets checked. See {OUT}")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"ERROR: {e}\n{e.stdout}")
    except (ValueError, KeyError, OSError, duckdb.Error) as e:
        sys.exit(f"ERROR: {e}")
