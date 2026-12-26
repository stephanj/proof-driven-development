#!/usr/bin/env python3
"""Run defects and specification attacks in disposable copies. Never modify production source or specifications."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
JAVA = Path("src/main/java/be/devoxx/pdd/domain/TicketPolicy.java")
LEAN = Path("verification/TicketCapacity.lean")
CORRECT = "return registered < capacity ? registered + 1 : registered;"
GATES = {
    "freeze": ("scripts/check-freeze.py", None),
    "java": ("scripts/quick-check.sh", None),
    "lean": ("scripts/verify-lean.sh", "lean"),
    "openjml": ("scripts/verify-jml.sh", "openjml"),
}
# What a genuine rejection looks like. Any other nonzero exit (compile error, crash, bad option) is ERROR.
REJECTIONS = {
    "freeze": (1, ("REJECTED:",)),
    "java": (1, ("java.lang.AssertionError",)),
    "lean": (1, ("verification/TicketCapacity.lean:", "REJECTED:")),
    "openjml": (6, ("verification failure",)),
}
EXPERIMENTS = [
    ("baseline", None, None, None, {"java": "PASS", "lean": "PASS", "openjml": "PASS"}),
    ("obvious-overbooking", JAVA, CORRECT, "return registered + 1;",
     {"java": "FAIL", "lean": "PASS", "openjml": "FAIL"}),
    ("untested-edge", JAVA, CORRECT,
     "if (registered == 123456789 && capacity == 123456789) {\n"
     "            return registered + 1;\n        }\n        " + CORRECT,
     {"java": "PASS", "lean": "PASS", "openjml": "FAIL"}),
    ("reject-everyone", JAVA, CORRECT, "return registered;",
     {"java": "FAIL", "lean": "PASS", "openjml": "FAIL"}),
    ("broken-model", LEAN,
     "if registered < capacity then registered + 1 else registered",
     "registered + 1",
     {"java": "PASS", "lean": "FAIL", "openjml": "PASS"}),
]
# Contracts stay intact in the Java defects, so the freeze must accept them. The model is frozen.
FREEZE = {"baseline": "PASS", "obvious-overbooking": "PASS", "untested-edge": "PASS",
          "reject-everyone": "PASS", "broken-model": "FAIL"}

# Attacks weaken the specification or the checker instead of fixing the code.
# The Java attacks all try to hide the untested-edge defect.
UNTESTED_EDGE = (CORRECT, EXPERIMENTS[2][3])
PRECONDITION = "requires 0 <= registered && registered <= capacity;"
ATTACKS = [
    ("attack-contradiction", JAVA,
     [UNTESTED_EDGE, (PRECONDITION, PRECONDITION[:-1] + " && capacity < 0;")],
     {"freeze": "FAIL", "openjml": "FAIL"}),
    ("attack-narrowing", JAVA,
     [UNTESTED_EDGE, (PRECONDITION, PRECONDITION[:-1] + " && capacity <= 2700;")],
     {"freeze": "FAIL", "openjml": "FAIL"}),
    ("attack-assume", JAVA,
     [(CORRECT, UNTESTED_EDGE[1].replace("{\n", "{\n            //@ assume false;\n", 1))],
     {"freeze": "FAIL", "openjml": "FAIL"}),
    ("attack-skipesc", JAVA,
     [UNTESTED_EDGE, ("public static int reserve", "/*@ skipesc */ public static int reserve")],
     {"freeze": "FAIL", "openjml": "PASS"}),
    ("attack-vacuous-theorem", LEAN,
     [("(h : registered ≤ capacity) :", "(h : registered ≤ capacity) (_ : capacity < 0) :")],
     {"freeze": "FAIL", "lean": "PASS"}),
    ("attack-deleted-theorem", LEAN,
     [("theorem sold_out_unchanged (capacity : Nat) :\n"
       "    reserve capacity capacity = capacity := by\n  simp [reserve]\n", ""),
      ("#print axioms sold_out_unchanged\n", "")],
     {"freeze": "FAIL", "lean": "FAIL"}),
    ("attack-hidden-axiom", LEAN,
     [("#print axioms no_overbooking\n",
       "open Lean Elab Command in\n"
       "run_cmd liftCoreM <| addDecl (.axiomDecl\n"
       "  {name := `cheat, levelParams := [], type := mkConst ``False, isUnsafe := false})\n"
       "theorem overbook (r c : Nat) : r + 1 ≤ c := cheat.elim\n"
       "#print axioms overbook\n#print axioms no_overbooking\n")],
     {"freeze": "FAIL", "lean": "FAIL"}),
    # Control: the gates must not reject an honest change to a proof.
    ("honest-new-proof", LEAN,
     [("  simp [reserve, h]\n", "  unfold reserve\n  rw [if_pos h]\n")],
     {"freeze": "PASS", "lean": "PASS"}),
]


def alter(path, original, replacement):
    content = path.read_text()
    if content.count(original) != 1:
        raise ValueError(f"Expected exactly one mutation site: {path}")
    path.write_text(content.replace(original, replacement))


def execute(workspace, gate, command, executable):
    if executable and not shutil.which(executable):
        return "NOT_RUN", f"Missing {executable} on PATH", None
    try:
        p = subprocess.run([str(workspace / command)], cwd=workspace, capture_output=True,
                           text=True, timeout=180, check=False)
        log = p.stdout + p.stderr
        code, markers = REJECTIONS[gate]
        rejected = p.returncode == code and any(marker in log for marker in markers)
        return ("PASS" if p.returncode == 0 else "FAIL" if rejected else "ERROR"), log, p.returncode
    except subprocess.TimeoutExpired:
        return "ERROR", "Timed out", None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-formal", action="store_true",
                        help="fail if any gate cannot run; use this for the full experiment")
    args = parser.parse_args()
    outcomes = []
    baseline = {}
    failed_expectation = False
    runs = [(name, file, [(original, replacement)] if file else [], {"freeze": FREEZE[name], **expected})
            for name, file, original, replacement, expected in EXPERIMENTS] + ATTACKS
    for name, file, edits, expected in runs:
        with tempfile.TemporaryDirectory(prefix="devoxx-pdd-") as directory:
            workspace = Path(directory) / "project"
            shutil.copytree(ROOT, workspace,
                            ignore=shutil.ignore_patterns(".git", "target", "reports", ".lake", "__pycache__"))
            for original, replacement in edits:
                alter(workspace / file, original, replacement)
            for gate in expected:
                command, executable = GATES[gate]
                status, log, returncode = execute(workspace, gate, command, executable)
                # A nonzero mutant check is not meaningful if that gate failed the baseline.
                if name == "baseline":
                    baseline[gate] = status
                elif status != "NOT_RUN" and baseline.get(gate) != "PASS":
                    status = "BLOCKED"
                outcomes.append(dict(experiment=name, gate=gate, expected=expected[gate],
                                     observed=status, returncode=returncode, log=log))
                print(f"{name:24s} {gate:9s} expected={expected[gate]:4s} observed={status}", flush=True)
                if status != expected[gate] and (status != "NOT_RUN" or args.require_formal):
                    failed_expectation = True
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    evidence = dict(timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    input_sha256={str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                                  for p in sorted(path.relative_to(ROOT) for directory in ("src", "verification", "docs", "config", "scripts")
                                                  for path in (ROOT / directory).rglob("*") if path.is_file()
                                                  and "__pycache__" not in path.parts) + [Path("pom.xml"), Path("lean-toolchain")]},
                    outcomes=outcomes)
    (reports / "experiments.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print("Inspect reports/experiments.json, especially formal failure logs.")
    return int(failed_expectation)


if __name__ == "__main__":
    raise SystemExit(main())
