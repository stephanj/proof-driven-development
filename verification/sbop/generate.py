"""Produce or validate an SBOP bundle for the checked-out commit."""
import argparse
import csv
import hashlib
from importlib.metadata import version, PackageNotFoundError
import json
from pathlib import Path
import platform
import runpy
import shutil
import subprocess
import sys
import tempfile
import uuid
import xml.etree.ElementTree as ET

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports/sbop"
SCHEMA = ROOT / "verification/sbop.schema.json"
TRACE = ROOT / "verification/traceability.csv"
MODEL = "verification/TicketCapacity.lean"
BASELINE = "verification/approved-baseline.json"
GRAPH = "reports/proof-graph/impact.tsv"
GAP = "No proof connects Java source or bytecode to Lean. The oracle samples transitions."
COMMANDS = {
    "freeze": "python3 scripts/check-freeze.py",
    "runtime": "./scripts/quick-check.sh",
    "maven": "mvn -B clean verify",
    "pit": "mvn -B org.pitest:pitest-maven:mutationCoverage",
    "model": "./scripts/verify-lean.sh",
    "oracle": "./scripts/verify-oracle.sh",
    "contracts": "./scripts/verify-jml.sh",
    "graph": "python3 verification/graph/proof_graph.py",
    "impact": f"python3 verification/impact/impact.py {GRAPH} {GRAPH} reserve",
    "replay": "python3 -I verification/replay/replay.py",
    "mutations": "python3 verification/mutations/run.py --require-formal",
    "experiments": "python3 scripts/experiments.py --require-formal",
}
OUTPUTS = {
    "maven": ["target/surefire-reports/TEST-*.xml", "target/checkstyle-result.xml",
              "target/spotbugsXml.xml"],
    "pit": ["target/pit-reports/index.html"],
    "graph": [GRAPH, "reports/proof-graph/metadata.json", "reports/proof-graph/declarations.json"],
    "replay": ["reports/replay/result.json", "reports/replay/*.log"],
    "mutations": ["reports/semantic-mutations.json"],
    "experiments": ["reports/experiments.json"],
}
TOOLS = {"runtime": ["java"], "maven": ["mvn", "java"], "pit": ["mvn", "java"],
         "model": ["lean"], "oracle": ["java", "lean"], "contracts": ["openjml"],
         "graph": ["lean", "dot", "duckdb"], "replay": ["lean", "lean4checker"],
         "mutations": ["java", "lean", "openjml"], "experiments": ["java", "lean", "openjml"]}
DEPENDENCIES = {"impact": "graph", "pit": "maven"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def read(path):
    def unique(items):
        result = dict(items)
        require(len(items) == len(result), f"duplicate key in {path}")
        return result
    return json.loads(path.read_text(), object_pairs_hook=unique)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def inputs():
    require(not git("status", "--porcelain"), "Use a clean checkout of the target commit")
    return {p: sha(ROOT / p) for p in git("ls-files", "-z").split("\0") if p}


def tools():
    result = {"python": platform.python_version(), "jsonschema": version("jsonschema")}
    for name in sorted(set().union(*TOOLS.values())):
        exe = shutil.which(name)
        try:
            if name == "duckdb":
                value = version(name)
            elif not exe:
                value = "NOT_RUN"
            elif name == "lean4checker":
                value = "sha256:" + sha(Path(exe))
            else:
                cmd = [exe, "-V" if name == "dot" else "--version"]
                value = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True,
                                                timeout=30).strip().splitlines()[0]
        except PackageNotFoundError:
            value = "NOT_RUN"
        except (OSError, IndexError, subprocess.SubprocessError):
            value = "ERROR"
        result[name] = value
    return result


def requirements():
    result = {}
    with TRACE.open(newline="") as stream:
        for row in csv.DictReader(stream):
            def values(field):
                return [] if row[field] == "NOT_PROVED" else row[field].split(";")
            model, contracts = values("lean_theorem"), values("java_jml_contract")
            tests = values("runtime_gate")
            gates = ["maven"]
            if row["requirement_id"] != "REQ-006":
                gates.append("runtime")
            if model:
                gates.extend(["model", "graph", "impact", "replay"])
            if contracts:
                gates.append("contracts")
            sampled = "TicketCapacityOracle" in tests
            if sampled:
                gates.append("oracle")
                tests.remove("TicketCapacityOracle")
            result[row["requirement_id"]] = dict(model_theorems=model, source_contracts=contracts,
                                                sampled_oracle=sampled, runtime_tests=tests, gates=gates)
    return result


def matrix(name, data, hashes):
    if name == "mutations":
        lab = runpy.run_path(str(ROOT / "verification/mutations/run.py"))
        gates = "freeze-python lean-python freeze-java lean-java boundary-java boundary-python oracle openjml"
        expected = {(case, gate): "FAIL" if gate in reject else "PASS"
                    for case, (_, _, _, reject) in lab["CASES"].items() for gate in gates.split()}
        require(data["survivors"] == data["inconclusive"] == [], "mutation gaps")
    else:
        lab = runpy.run_path(str(ROOT / "scripts/experiments.py"))
        expected = {(case, gate): status for case, *_, checks in lab["EXPERIMENTS"] + lab["ATTACKS"]
                    for gate, status in checks.items()}
        expected.update({(case, "freeze"): status for case, status in lab["FREEZE"].items()})
        required = {p: h for p, h in hashes.items()
                    if p.startswith(("src/", "verification/", "docs/", "config/", "scripts/"))
                    or p in ("pom.xml", "lean-toolchain")}
        require(data["input_sha256"] == required, "stale experiments")
    for item in data["outcomes"]:
        key = item["experiment"], item["gate"]
        require(key in expected and item["expected"] == item["observed"] == expected.pop(key),
                f"contradictory outcome {key}")
    require(not expected, "missing outcomes")


def check_pass(name, folder, context, log):
    hashes, commit = context["inputs"], context["commit"]
    for pattern in OUTPUTS.get(name, []):
        require(any(f.stat().st_size for f in folder.glob(pattern)), f"missing {pattern}")
    if name == "freeze":
        require(log.startswith("PASS:") and "REJECTED:" not in log, "invalid freeze log")
    elif name == "runtime":
        for label in ("unit/boundary", "application integration", "concurrency", "HTTP end-to-end"):
            require("PASS: " + label in log, f"missing {label} result")
    elif name == "graph":
        meta = read(folder / "reports/proof-graph/metadata.json")
        require(meta["commit"] == commit and meta["dirty"] is False
                and meta["lean"] == context["tools"]["lean"]
                and {MODEL, "verification/traceability.csv", "docs/SPEC.md"} <= meta["sha256"].keys()
                and all(hashes[k] == v for k, v in meta["sha256"].items()), "stale graph")
        graph = runpy.run_path(str(ROOT / "verification/impact/impact.py"))["Graph"](folder / GRAPH)
        require(graph.revision == f"{commit} (clean)", "wrong graph revision")
    elif name == "impact":
        lab = runpy.run_path(str(ROOT / "verification/impact/impact.py"))
        graph = lab["Graph"](folder.parent / "graph" / GRAPH)
        require(log.strip() == lab["compare"](graph, graph, ["reserve"]), "impact mismatch")
    elif name == "replay":
        data = read(folder / "reports/replay/result.json")
        require(data["commit"] == commit and data["dirty"] is False
                and data["lean"] == context["tools"]["lean"]
                and data["source_sha256"] == hashes[MODEL] and data["baseline_sha256"] == hashes[BASELINE]
                and "sha256:" + data["checker_sha256"] == context["tools"]["lean4checker"]
                and data["secondary_kernel"] == "NOT_RUN"
                and all(data[k] == "PASS" for k in ("status", "same_kernel_replay", "statements",
                                                    "axiom_allowlist"))
                and data["mismatched_statement_rejected"] is data["unapproved_axiom_rejected"] is True,
                "invalid replay")
    elif name in ("mutations", "experiments"):
        matrix(name, read(folder / OUTPUTS[name][0]), hashes)
    elif name == "pit":
        require("BUILD SUCCESS" in log and "BUILD FAILURE" not in log, "invalid PIT log")
    elif name == "maven":
        require("BUILD SUCCESS" in log and "BUILD FAILURE" not in log, "invalid Maven log")
        for test in {t for row in requirements().values() for t in row["runtime_tests"]}:
            suite = ET.parse(folder / f"target/surefire-reports/TEST-be.devoxx.pdd.{test}.xml").getroot()
            require(suite.get("name") == "be.devoxx.pdd." + test and int(suite.attrib["tests"]) > 0
                    and all(int(suite.attrib[k]) == 0 for k in ("errors", "failures", "skipped")),
                    f"incomplete suite {test}")
    elif name == "oracle":
        require("PASS: Lean oracle matched Java TicketPolicy.reserve on " in log, "missing oracle result")
    elif name == "model":
        for row in requirements().values():
            for theorem in row["model_theorems"]:
                require(f"'{theorem}' " in log, f"missing theorem {theorem}")


def outcome(name, code, log):
    if type(code) is int and code == 0:
        return "PASS"
    if code == "unavailable":
        return "NOT_RUN"
    if name == "replay":
        return {1: "FAIL", 2: "NOT_RUN"}.get(code, "ERROR")
    markers = {"freeze": ("REJECTED:",), "runtime": ("AssertionError",),
               "model": ("REJECTED:", "TicketCapacity.lean:"),
               "contracts": ("verification failure",), "oracle": ("Java/Lean mismatch",),
               "maven": ("There are test failures", "checkstyle violations", "bugs found"),
               "pit": ("below threshold",)}
    if code == (6 if name == "contracts" else 1):
        if any(m in log for m in markers.get(name, ())):
            return "FAIL"
        if name in ("mutations", "experiments") and "expected=" in log and "Traceback" not in log:
            return "ERROR" if "observed=ERROR" in log else "FAIL"
    return "ERROR"


def record(name, folder, context, previous):
    receipt = read(folder / "receipt.json")
    require(receipt["commit"] == context["commit"] and receipt["run"] == context["run"]
            and receipt["command"] == COMMANDS[name], f"stale {name} receipt")
    files = {f.relative_to(folder).as_posix(): sha(f) for f in folder.rglob("*")
             if f.is_file() and f != folder / "receipt.json"}
    require(files == receipt["files"], f"changed {name} evidence")
    log = (folder / "output.log").read_text()
    status = outcome(name, receipt["exit"], log)
    error = None
    if status == "PASS":
        try:
            if name != "freeze":
                require(previous["freeze"]["status"] == "PASS", "failed freeze")
            require(all(context["tools"][t] not in ("ERROR", "NOT_RUN") for t in TOOLS.get(name, [])),
                    "tool unavailable")
            if name in DEPENDENCIES:
                require(previous[DEPENDENCIES[name]]["status"] == "PASS", "failed prerequisite")
            check_pass(name, folder, context, log)
        except (ValueError, KeyError, OSError, TypeError, ET.ParseError) as exc:
            status, error = "ERROR", str(exc)
    return dict(status=status, error=error, log=f"{name}/output.log",
                evidence={f"{name}/{k}": v for k, v in files.items()},
                receipt_sha256=sha(folder / "receipt.json"))


def aggregate(gates):
    statuses = {gate["status"] for gate in gates.values()}
    return next(s for s in ("ERROR", "FAIL", "NOT_RUN", "PASS") if s in statuses)


def manifest(context, gates):
    spec = (ROOT / "docs/SPEC.md").read_text()
    assumptions = [spec.split("## Preconditions\n")[1].split("\n\n")[0].strip(),
                   spec.split("## Trust boundary\n")[1].strip()]
    status = aggregate(gates)
    return dict(context, version=1, status=status, gates=gates, requirements=requirements(),
                assumptions=assumptions, java_lean_equivalence=GAP, secondary_kernel="NOT_RUN",
                impact_scope="WHAT_IF reserve", replay_scope="same Lean kernel")


def validated_manifest(folder):
    data = read(folder / "sbop.json")
    Draft202012Validator(read(SCHEMA)).validate(data)
    require(data["commit"] == git("rev-parse", "HEAD") and data["inputs"] == inputs(), "stale SBOP")
    context = read(folder / "context.json")
    require(context == {k: data[k] for k in ("commit", "inputs", "tools", "run")}, "wrong context")
    gates = {}
    for name in COMMANDS:
        gates[name] = record(name, folder / name, context, gates)
    require(data == manifest(context, gates), "SBOP contradicts evidence")
    return data


def validate(folder):
    return validated_manifest(folder)["status"]


def collect(work, folder, context, name, gates):
    folder.mkdir()
    cmd = COMMANDS[name]
    missing = [t for t in TOOLS.get(name, []) if context["tools"][t] in ("ERROR", "NOT_RUN")]
    prerequisite = DEPENDENCIES.get(name, "freeze")
    if name != "freeze" and gates[prerequisite]["status"] != "PASS":
        code, log = "unavailable", f"Blocked by {prerequisite}"
    elif missing:
        code = "error" if any(context["tools"][t] == "ERROR" for t in missing) else "unavailable"
        log = "Unavailable tools: " + ", ".join(missing)
    else:
        try:
            p = subprocess.run(cmd.split(), cwd=work, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True, timeout=900)
            code, log = p.returncode, p.stdout
        except (OSError, subprocess.SubprocessError) as exc:
            code, log = "error", str(exc)
    (folder / "output.log").write_text(log)
    for pattern in OUTPUTS.get(name, []):
        for source in work.glob(pattern):
            dest = folder / source.relative_to(work)
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, dest)
    files = {f.relative_to(folder).as_posix(): sha(f) for f in folder.rglob("*") if f.is_file()}
    write(folder / "receipt.json", dict(commit=context["commit"], run=context["run"],
                                        command=cmd, exit=code, files=files))
    gates[name] = record(name, folder, context, gates)
    print(name, gates[name]["status"], gates[name]["error"] or "", flush=True)


def generate():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    context = dict(commit=git("rev-parse", "HEAD"), inputs=inputs(), run=uuid.uuid4().hex, tools=tools())
    write(OUT / "context.json", context)
    gates = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "checkout"
        git("worktree", "add", "--quiet", "--detach", str(work), context["commit"])
        try:
            for name in COMMANDS:
                collect(work, OUT / name, context, name, gates)
        finally:
            git("worktree", "remove", "--force", str(work))
    write(OUT / "sbop.json", manifest(context, gates))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate", type=Path, help="check an existing bundle against HEAD")
    args = parser.parse_args()
    if args.validate is None:
        generate()
    status = validate(args.validate or OUT)
    print("SBOP", status)
    sys.exit(0 if status == "PASS" else 1)
