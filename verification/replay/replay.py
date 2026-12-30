#!/usr/bin/env python3
"""Rebuild TicketCapacity from source and replay the compiled proof in a fresh process."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports" / "replay"
SOURCE = ROOT / "verification" / "TicketCapacity.lean"
BASELINE = ROOT / "verification" / "approved-baseline.json"
PIN = "leanprover/lean4:v4.19.0"


class Rejected(Exception):
    """The evidence violates the approved policy."""


def command(args, work, log, *, stdin=None):
    # Only the disposable directory and this toolchain's standard library are searchable.
    env = {"PATH": os.environ["PATH"], "HOME": str(work), "LEAN_PATH": str(work)}
    result = subprocess.run(args, cwd=work, env=env, input=stdin, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180)
    (REPORTS / log).write_text(result.stdout)
    return result


def same_statements(source, baseline):
    # Use the repository's frozen normalization and escape checks on the disposable file.
    spec = importlib.util.spec_from_file_location("freeze", ROOT / "scripts/check-freeze.py")
    freeze = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(freeze)
    freeze.LEAN = source
    errors = []
    return freeze.lean_statements(errors) == baseline and not errors


def run(report):
    baseline = json.loads(BASELINE.read_text())["lean_statements"]
    source = SOURCE.read_text()
    report["source_sha256"] = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    report["baseline_sha256"] = hashlib.sha256(BASELINE.read_bytes()).hexdigest()
    if (ROOT / "lean-toolchain").read_text().strip() != PIN:
        raise RuntimeError("Unexpected toolchain pin")
    lean = shutil.which("lean")
    checker = shutil.which("lean4checker")
    if not lean or not checker:
        report.update(status="NOT_RUN", reason="Both lean and lean4checker are required")
        return
    report["checker_sha256"] = hashlib.sha256(Path(checker).read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        (work / "lean-toolchain").write_text(PIN + "\n")
        version = command([lean, "--version"], work, "version.log")
        if version.returncode or not re.search(r"version 4\.19\.0[, )]", version.stdout):
            raise RuntimeError("Expected Lean 4.19.0, see version.log")
        report["lean"] = version.stdout.strip()
        model = work / "TicketCapacity.lean"
        model.write_text(source)
        if not same_statements(model, baseline):
            raise Rejected("Model differs from the approved statements")
        report["statements"] = "PASS"
        build = command([lean, "-o", "TicketCapacity.olean", model.name], work, "compile.log")
        if build.returncode:
            raise RuntimeError("Compilation failed, see compile.log")
        replay = command([checker, "--verbose", "TicketCapacity"], work, "kernel.log")
        if replay.returncode or "replaying TicketCapacity" not in replay.stdout.splitlines():
            raise RuntimeError("Kernel replay did not complete, see kernel.log")
        report["same_kernel_replay"] = "PASS"

        # Re-query all approved declarations from the new object, including monotonic
        # (which has no row in traceability.csv). Ignore the submission's print output.
        names = [s.split()[1] for s in baseline if s.startswith("theorem ")]
        queries = "import TicketCapacity\n" + "".join(f"#print axioms {n}\n" for n in names)
        inquiry = work / "Audit.lean"
        inquiry.write_text(queries)
        audit = command([lean, inquiry.name], work, "axioms.log")
        if audit.returncode or not names or any(f"'{n}' " not in audit.stdout for n in names):
            raise RuntimeError("Incomplete axiom report, see axioms.log")
        check = [sys.executable, "-I", ROOT / "scripts/check-axioms.py"]
        verdict = command(check, work, "allowlist.log", stdin=audit.stdout)
        if verdict.returncode == 1 and "REJECTED:" in verdict.stdout:
            raise Rejected("Axiom policy rejected the module, see allowlist.log")
        verdict.check_returncode()
        report["axiom_allowlist"] = "PASS"

        # A true but weaker theorem must still violate the frozen specification.
        changed = source.replace("registered ≤ reserve registered capacity := by",
                                 "0 ≤ reserve registered capacity := by", 1)
        if changed == source:
            raise RuntimeError("Statement fixture no longer matches the source")
        model.write_text(changed)
        command([lean, model.name], work, "weaker-statement.log").check_returncode()
        if same_statements(model, baseline):
            raise Rejected("Statement mutation was accepted")
        report["mismatched_statement_rejected"] = True
        model.write_text(source)

        # A valid Lean theorem that depends on a new axiom must fail the allowlist.
        inquiry.write_text(queries + "axiom unapprovedReplayFixture : True\n"
                           "theorem replayFixture : True := unapprovedReplayFixture\n"
                           "#print axioms replayFixture\n")
        bad = command([lean, inquiry.name], work, "fixture.log")
        bad.check_returncode()
        verdict = command(check, work, "fixture-allowlist.log", stdin=bad.stdout)
        expected = "REJECTED: replayFixture uses unapproved axioms: unapprovedReplayFixture"
        if verdict.returncode != 1 or expected not in verdict.stdout.splitlines():
            raise RuntimeError("Expected specific axiom rejection, see fixture-allowlist.log")
        report["unapproved_axiom_rejected"] = True
        report["status"] = "PASS"


def main():
    REPORTS.mkdir(exist_ok=True, parents=True)
    for name in REPORTS.glob("*.log"):
        name.unlink()
    report = {"status": "ERROR", "same_kernel_replay": "NOT_RUN", "secondary_kernel": "NOT_RUN"}
    try:
        report["commit"] = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        report["dirty"] = bool(subprocess.check_output(
            ["git", "status", "--porcelain", "--", "verification", "scripts", "lean-toolchain"],
            cwd=ROOT, text=True))
        run(report)
    except Rejected as exc:
        report.update(status="FAIL", reason=str(exc))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        report.update(status="ERROR", reason=str(exc))
    rendered = json.dumps(report, indent=2) + "\n"
    (REPORTS / "result.json").write_text(rendered)
    print(rendered, end="")
    return {"PASS": 0, "FAIL": 1, "NOT_RUN": 2, "ERROR": 3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
