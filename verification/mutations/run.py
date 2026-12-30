"""Run PDD-04 semantic mutations from clean, disposable copies of the lab."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
POLICY = "src/main/java/be/devoxx/pdd/domain/TicketPolicy.java"
MODEL = "verification/TicketCapacity.lean"
ORIGINAL = "return registered < capacity ? registered + 1 : registered;"
# Each fixture records only the gates that must reject it. Every other gate must pass.
DEFECT = {"boundary-python", "boundary-java", "oracle", "openjml"}
CASES = {
    "baseline": (None, None, None, set()),
    "extra-seat": (POLICY, ORIGINAL,
                   "return registered < capacity || registered == 2700 && capacity == 2700"
                   " ? registered + 1 : registered;", DEFECT),
    "refuse-last": (POLICY, ORIGINAL,
                    "return capacity - registered > 1 ? registered + 1 : registered;", DEFECT),
    # The implementation stays correct. Its caller cannot establish this stronger precondition.
    "exclude-zero": (POLICY, "requires 0 <= registered && registered <= capacity;",
                     "requires 0 < capacity && 0 <= registered && registered <= capacity;",
                     {"freeze-python", "freeze-java", "openjml"}),
    "equivalent-proof": (MODEL, "  simp [reserve]\n",
                         "  unfold reserve\n  rw [if_neg (Nat.lt_irrefl capacity)]\n", set()),
}
EXPECTED = {(0, 0): 0, (2699, 2700): 2700, (2700, 2700): 2700,
            (2147483646, 2147483647): 2147483647, (2147483647, 2147483647): 2147483647}


def run(work, command, reject=None, stdin="", **env):
    try:
        p = subprocess.run(command, cwd=work, input=stdin, text=True, capture_output=True,
                           timeout=180, env={**os.environ, **env})
    except FileNotFoundError as e:
        return "NOT_RUN", "", str(e)
    except (OSError, subprocess.TimeoutExpired) as e:
        return "ERROR", "", str(e)
    status = "PASS" if p.returncode == 0 else "ERROR"
    if reject and p.returncode == reject[0] and reject[1] in p.stdout + p.stderr:
        status = "FAIL"
    return status, p.stdout, p.stderr


def boundaries(work):
    compiled = run(work, ["java", "-m", "jdk.compiler/com.sun.tools.javac.Main", "-d", ".",
                          POLICY, "verification/mutations/BoundaryCases.java"])
    if compiled[0] != "PASS":
        return compiled, compiled
    result = run(work, ["java", "-cp", ".", "BoundaryCases"], (1, "MISMATCH:"))
    if result[0] not in ("PASS", "FAIL"):
        return result, result
    try:
        rows = [tuple(map(int, line.split())) for line in result[1].splitlines()]
        actual = {(r, c): value for r, c, value in rows}
        if len(rows) != len(EXPECTED) or actual.keys() != EXPECTED.keys():
            raise ValueError("Missing or duplicate boundary vectors")
    except ValueError as e:
        return result, ("ERROR", result[1], str(e))
    return result, ("PASS" if actual == EXPECTED else "FAIL", result[1], "")


def oracle(work, vectors):
    if vectors[0] not in ("PASS", "FAIL"):
        return "BLOCKED", "", "No valid boundary vectors"
    compiled = run(work, ["lean", "-o", "TicketCapacity.olean", MODEL])
    if compiled[0] != "PASS":
        return compiled
    return run(work, ["lean", "--run", "verification/TicketCapacityOracle.lean"],
               (1, "Java/Lean mismatch for"), vectors[1], LEAN_PATH=str(work))


def check(work):
    for lang in ("python", "java"):
        command = (["python3", "scripts/check-freeze.py"] if lang == "python"
                   else ["java", "scripts/java/CheckFreeze.java"])
        yield "freeze-" + lang, run(work, command, (1, "REJECTED: frozen content changed"))
        if shutil.which("lean"):
            yield "lean-" + lang, run(work, ["bash", "scripts/verify-lean.sh"], PDD_CHECKS=lang)
        else:
            yield "lean-" + lang, ("NOT_RUN", "", "Missing lean")
    java, python = boundaries(work)
    yield "boundary-java", java
    yield "boundary-python", python
    yield "oracle", oracle(work, python)
    if shutil.which("openjml"):
        yield "openjml", run(work, ["bash", "scripts/verify-jml.sh"], (6, "verification failure"))
    else:
        yield "openjml", ("NOT_RUN", "", "Missing openjml")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-formal", action="store_true", help="also fail for unavailable Lean or OpenJML")
    args = parser.parse_args()
    outcomes, baseline, survivors, incomplete = [], {}, [], []
    failed = False
    for name, (path, old, new, reject) in CASES.items():
        with tempfile.TemporaryDirectory(prefix="ticket-mutation-") as directory:
            work = Path(directory) / "lab"
            shutil.copytree(ROOT, work, ignore=shutil.ignore_patterns(
                ".git", "reports", "target", "__pycache__", ".lake", ".venv", "*.olean", "*.class"))
            if path:
                source = (work / path).read_text()
                if source.count(old) != 1:
                    raise ValueError(f"{name}: expected exactly one matching fixture site in {path}")
                (work / path).write_text(source.replace(old, new))
            observed = {}
            for gate, (status, output, error) in check(work):
                expected = "FAIL" if gate in reject else "PASS"
                if name == "baseline":
                    baseline[gate] = status
                elif baseline[gate] != "PASS" and status != "NOT_RUN":
                    status = "BLOCKED"
                observed[gate] = status
                optional = gate.startswith("lean-") or gate in ("oracle", "openjml")
                if status != expected and not (status == "NOT_RUN" and optional and not args.require_formal):
                    failed = True
                print(f"{name:18} {gate:16} expected={expected} observed={status}", flush=True)
                outcomes.append(dict(experiment=name, gate=gate, expected=expected, observed=status,
                                     stdout=output, stderr=error))
            if reject:
                semantic = [observed[g] for g in reject if not g.startswith("freeze-")]
                if all(value == "PASS" for value in semantic):
                    survivors.append(name)
                elif "FAIL" not in semantic:
                    incomplete.append(name)
    report = ROOT / "reports" / "semantic-mutations.json"
    report.parent.mkdir(exist_ok=True)
    report.write_text(json.dumps(dict(outcomes=outcomes, survivors=survivors, inconclusive=incomplete),
                                 indent=2) + "\n")
    print(f"Survivors: {survivors}. Inconclusive: {incomplete}. See {report}")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
