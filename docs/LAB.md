# Proof-Driven Development — Devoxx Java Lab

A runnable experiment asking: **can deductive verification detect a requirement violation that a realistic finite test suite misses?** This fictional Devoxx service accepts ticket reservations until its capacity is exhausted.

**Not the actual Devoxx registration system**, not a production-ready solution, and no regulatory-compliance guarantee.

For a clean, credential-free audit from the specification to the dashboard, start at [step 8](#step-8--audit-the-last-seat).

## Step 0 — prerequisites

- Java 27 JDK (the quick checks can also use Java 27's compiler module), Bash, Python 3. The checks in `scripts/java` do the same work without Python.
- Maven 3.9+ (for JUnit, jqwik, ArchUnit, Checkstyle, SpotBugs and PIT).
- Lean via [elan](https://lean-lang.org/install/) (the repository pins Lean 4.19.0).
- [OpenJML](https://www.openjml.org/tutorial/Installation), 21.x (bundled Java 21 verification toolchain; the pure policy remains Java 21 source-compatible): download the matching OS release from [OpenJML releases](https://github.com/OpenJML/OpenJML/releases) and make its executable available on PATH.
- Use a supported Mac/Linux installation; if OpenJML has no package for your host, use a supported Linux VM. Record tool versions.

## Step 1 — Freeze the requirements first

Read `docs/SPEC.md` before reading code. Check the existing approval of the specification, ADRs, Lean theorem statements and JML contracts. REQ-001..003 are the mathematical domain properties; REQ-007 is covered by a JML constructor contract and a test; REQ-004..006 are application/architecture rules tested separately. The [audit roadmap](../backlog/tasks) records the current acceptance criteria.

```bash
python3 scripts/check-freeze.py
# Or: java scripts/java/CheckFreeze.java
```

This compares the specification, JML contracts, Lean theorem statements and gate configuration with `verification/approved-baseline.json`. After a reviewed change, a human runs it with `--approve` and commits the diff. Agents must not.

## Step 2 — Run the baseline without downloads

```bash
./scripts/quick-check.sh
```

This compiles code with strict javac warnings, checks 5,160 unit/boundary transitions, 11,000 seeded property samples, the application and 100 concurrent attempts, and tests the actual HTTP service over loopback, including 40 simultaneous attempts for 16 tickets. No Maven dependencies are needed.

## Step 3 — Launch and use the real API

```bash
./scripts/serve.sh 2 8080
# Or use Maven: mvn -B package
# java -cp target/classes be.devoxx.pdd.http.Main 2 8080
```

In another terminal:
```bash
curl -i http://127.0.0.1:8080/tickets
curl -i -X POST http://127.0.0.1:8080/tickets/reserve  # 201
curl -i -X POST http://127.0.0.1:8080/tickets/reserve  # 201
curl -i -X POST http://127.0.0.1:8080/tickets/reserve  # 409
curl -i http://127.0.0.1:8080/tickets                 # registered=2
```

Restart with capacity 2700 if desired. Ctrl-C to stop. Loopback-only, one JVM, in-memory, not for production.

## Step 4 — Modern Java quality gates

```bash
mvn -B clean verify
mvn -B org.pitest:pitest-maven:mutationCoverage
```

| Gate | Implementation | Evidence |
| --- | --- | --- |
| Compile/warnings | quick-check script | console |
| Style and static analysis | Checkstyle, SpotBugs | target reports |
| Unit, integration, concurrency, HTTP E2E | JUnit 5 | Surefire XML |
| Property testing | jqwik | Surefire XML |
| Architecture | ArchUnit | Surefire XML |
| Mutation | PIT on TicketPolicy, threshold >=80% | target/pit-reports |

These are configured and version-pinned in Maven. Maven dependencies require access to Maven Central. Broader security scans, browser tests, performance tests, multi-node storage and disaster recovery are future extensions, not silently counted as passed.

## Step 5 — Formal verification

```bash
./scripts/verify-lean.sh
./scripts/verify-jml.sh
```

Lean proves the Nat model of one reservation transition and, by induction, of any number of serialized attempts; OpenJML ESC checks `TicketPolicy` and its caller `TicketInventory` against JML, and rejects contradictory preconditions. **Lean does not verify Java bytecode here.** The contract mapping is human-reviewed, not itself mechanically proved. `./scripts/verify-oracle.sh` tests it by comparing the Java method with the executable Lean model on 16,160 transitions. `check-axioms.py` fails if a theorem named in the traceability file is missing or depends on an axiom outside the allowlist. Neither checker proves the HTTP server or concurrency correctness here.

## Step 6 — Challenge the hypothesis

```bash
python3 scripts/experiments.py --require-formal
```

The runner makes a fresh disposable copy per experiment, edits the implementation, model or approved assumptions according to the fixture, runs the gates and writes honest results and input hashes to `reports/experiments.json`. A nonzero exit counts as FAIL only when it is a recognised rejection; anything else is ERROR. A tool missing or failed on the baseline makes that gate unavailable as evidence. Run without `--require-formal` to explore Java-only checks, but that is not full verification.

Expected outcomes (hypotheses; inspect evidence):

| Defect | Sampled Java tests | Lean model proof | OpenJML Java contract |
| --- | --- | --- | --- |
| Unmodified baseline | pass | pass | pass |
| Always increment including when sold out | fail | pass (unchanged model) | fail |
| Overbook only at full capacity 123,456,789 | pass (deliberate sample gap) | pass (unchanged model) | fail |
| Always reject reservations | fail | pass (unchanged model) | fail |
| Modify only the Lean model to always increment | pass (unchanged Java) | fail | pass (unchanged Java) |

The runner also checks the specification freeze for each defect. It accepts the three Java defects, because they leave the contracts intact, and rejects the changed Lean model.

Seven `attack-*` experiments then weaken the specification or the checker instead of the code, and `honest-new-proof` is a control that must pass. See "Attacking the specification" in the README for the expected outcomes. The freeze results need no formal tools, so they also run in the Java workflow.

`java scripts/java/Experiments.java --require-formal` runs the same experiments with the Java checks. `./scripts/compare-checks.sh --require-formal` runs both versions and fails if they disagree. Change both versions together.

The decisive case is the isolated, legal-input defect outside the test sample. It cannot be caught merely by checking that an unrelated Lean model still has proofs. OpenJML is the separate implementation-level gate. A negative tool exit must also be inspected: timeout or unrelated tooling errors are not evidence of a rejected theorem.

This is a deliberately constructed demonstration, not statistical evidence that all formal verification outperforms all tests. Once the counterexample is known, add it as a regression test. Mutation testing answers another question: whether the tests kill the generated source/bytecode mutants, not whether all imaginable errors are absent.

## Step 7 — Protect the pipeline

```bash
./scripts/verify-all.sh
python3 scripts/experiments.py --require-formal
```

Use these commands on a provisioned CI runner with trusted, version-recorded Maven/Lean/OpenJML installations. Both fail closed for missing formal tools. Separate hosted GitHub Actions workflows are included for Java and formal checks. The formal workflow provisions pinned Lean 4.19.0 and checksum-verified OpenJML 21.0.29 on Ubuntu 24.04, then runs the full controlled experiment. These workflows must complete successfully before claiming verification; branch protection still needs to require both checks and code owner review before merging. Without it, the freeze and `.github/CODEOWNERS` only make a weakened specification visible. Preserve reports, source hashes and commit SHA. Review proof and requirement changes independently.

### Dependency updates

Dependabot proposes Maven and GitHub Actions updates every Monday. The freeze ignores plain version numbers in `pom.xml` and the workflows, so these pull requests are judged by the other gates and by the person who merges them. That also means the freeze does not notice a downgrade: read the version changes before merging. Everything else in those files stays frozen, including thresholds, plugin settings, workflow steps, and any action referenced by a branch or commit instead of a version. Lean and OpenJML versions are updated by hand.

## Step 8 — Audit the last seat

Start here for a complete proof audit without AI credentials. From an existing
clone, create a clean worktree for the revision you want to inspect. Use a
trusted checkout because the checks run code from that commit. The commands
below use Bash on Linux. Keep this shell open through step 11.

```bash
project=$(git rev-parse --show-toplevel)
revision=$(git rev-parse HEAD)
lab=$(mktemp -d)
git worktree add --detach "$lab/project" "$revision"
cd "$lab/project"
git status --short
git rev-parse HEAD
python3 -m venv "$lab/venv"
source "$lab/venv/bin/activate"
python3 -m pip install -r verification/sbop/requirements.txt
```

Use Python 3.11 or later, Git, Graphviz (`dot`) and the Java, Maven, Lean
and OpenJML tools from step 0. For the [replay](../verification/replay/README.md)
build lean4checker at the revision below outside the project. If you already
have this build, put its executable and the real Lean 4.19.0 binaries on
PATH. The replay uses a temporary home directory, so an elan shim alone
may lose its toolchain.

```bash
# One-time build if lean4checker is missing. Run from the project root.
if ! command -v lean4checker >/dev/null; then
  git clone https://github.com/leanprover/lean4checker.git "$lab/checker"
  (cd "$lab/checker" &&
    git checkout --detach e11f65c651edd58d68ba260015d2bfde5102cd7f &&
    lake build lean4checker)
  export PATH="$lab/checker/.lake/build/bin:$PATH"
fi
if command -v elan >/dev/null; then
  export PATH="$(dirname "$(elan which lean)"):$PATH"
fi
java -version
mvn -version
lean --version
openjml --version
dot -V
command -v lean4checker
python3 scripts/check-freeze.py
./scripts/quick-check.sh
```

Stop if the freeze rejects this checkout. Only a human can review a proposed
change to approved inputs. Run the full release checks in step 7 before making
a release decision. The following focused experiments help interpret them.

### Trace REQ-002

At 2,699 registrations and capacity 2,700, refusing the next person still
satisfies the upper bound. [REQ-002](SPEC.md) requires exactly one increment.
Follow its [traceability row](../verification/traceability.csv) across three
independent questions.

| Question | Evidence to inspect |
| --- | --- |
| What does the model guarantee? | [Lean](../verification/TicketCapacity.lean) proves `accepts_when_available` for one transition and `registered_after_attempts` for a sequence starting empty. The bounded model also has corresponding theorems. |
| Does the implementation honor its contract? | Read the increment postcondition on [TicketPolicy.reserve](../src/main/java/be/devoxx/pdd/domain/TicketPolicy.java). OpenJML checks the source. The oracle compares sampled outputs with Lean. |
| What does the caller see? | [REQ-005](SPEC.md) separately covers HTTP 201 and 409. [TicketServer](../src/main/java/be/devoxx/pdd/http/TicketServer.java) maps the inventory result to the response. |

![The approved requirements lead to separate Lean, Java and HTTP evidence. The commit record links their outcomes to an offline dashboard and human review.](diagrams/proof-audit.svg)

### Inspect dependencies and replay the proof

```bash
python3 verification/graph/proof_graph.py
graph=reports/proof-graph/impact.tsv
python3 verification/impact/impact.py "$graph" "$graph" reserve >reports/impact-python.txt
java verification/impact/ProofImpact.java "$graph" "$graph" reserve >reports/impact-java.txt
diff -u reports/impact-python.txt reports/impact-java.txt
grep 'head REQ-' reports/impact-python.txt
python3 -I verification/replay/replay.py
cat reports/replay/result.json
```

The same graph on both sides asks what a change to `reserve` would affect.
Follow `reserve → registeredAfter → registered_after_attempts`. The mapped
paths cover REQ-001 through REQ-003. REQ-004 still needs concurrency tests.
For two different revisions, follow the [impact guide](../verification/impact/README.md).
Missing or incompatible graphs require full review.

Replay recompiles from source, checks the approved statements and allowed
axioms, and exercises two negative controls. Check the commit, clean state
and both rejection flags. A successful replay uses the same Lean kernel.
The separate kernel implementation remains `NOT_RUN`. See
[ADR-0002](adr/0002-java-27-toolchain.md) for compatibility limits.

## Step 9 — Try to falsify the implementation

```bash
python3 verification/mutations/run.py --require-formal
python3 - <<'PY'
import json
from pathlib import Path
data = json.loads(Path("reports/semantic-mutations.json").read_text())
for row in data["outcomes"]:
    if row["experiment"] == "refuse-last":
        print(row["gate"], row["expected"], row["observed"])
print("Survivors", data["survivors"], "Inconclusive", data["inconclusive"])
PY
```

The [mutation runner](../verification/mutations/README.md) changes the Java
condition to `capacity - registered > 1` in a temporary copy. Compare the
Lean results with the Java boundary check, oracle and OpenJML. The model
remains true while Java now refuses the final ticket. A recognized rejection
is the expected result for those implementation checks. A timeout provides
no such evidence.

### Break only the HTTP response

This optional control uses a disposable archive of HEAD. It changes the
sold-out response to HTTP 200 without touching the model, Java policy,
approved inputs or tests. The subshell succeeds only when the expected
HTTP assertion is present after the other checks pass.

```bash
(
  set -eu
  demo=$(mktemp -d)
  trap 'rm -rf "$demo"' EXIT
  git archive HEAD | tar -x -C "$demo"
  cd "$demo"
  python3 - <<'PY'
from pathlib import Path
p = Path("src/main/java/be/devoxx/pdd/http/TicketServer.java")
source = p.read_text()
old = "result.accepted() ? 201 : 409"
assert source.count(old) == 1
p.write_text(source.replace(old, "result.accepted() ? 201 : 200"))
PY
  python3 scripts/check-freeze.py
  ./scripts/verify-lean.sh
  ./scripts/verify-jml.sh
  if ./scripts/quick-check.sh >http.log 2>&1; then
    echo "Unexpected acceptance" >&2
    exit 1
  fi
  cat http.log
  grep -F 'AssertionError' http.log | grep '409.*200'
)
```

The unchanged policy can still return the correct count. Only the HTTP
test in this sequence observes the incorrect status code. See
[ADR-0001](adr/0001-domain-and-concurrency.md) for the single-JVM boundary.

## Step 10 — Compare review findings

```bash
python3 verification/reviews/run.py
python3 -m json.tool reports/reviews.json
```

Compare `baseline` and `refuse-last`. Inspect the counterexamples and their
reproduction commands. Synthetic responses exercise the comparison logic.
Both live reviewers should show `NOT_RUN` and zero attempts. The optional
[live mode](../verification/reviews/README.md) requires provider access and
permission to send the packet. Only a human can approve changed assumptions.

## Step 11 — Validate the record and inspect the dashboard

```bash
python3 -m unittest discover -s verification/sbop
python3 verification/sbop/generate.py
```

The [Software Bill of Proofs](../verification/sbop/README.md) reruns the
gates in another detached worktree. It replaces `reports/sbop/`. Existing
standalone logs and agent opinions cannot turn a failed gate into a pass.
A nonzero result blocks release. If a partial bundle was written, inspect
it using these commands separately, even if the previous command failed.

```bash
python3 verification/sbop/generate.py --validate reports/sbop
```

```bash
python3 verification/sbop/dashboard.py
```

Open `reports/sbop/dashboard.html` offline. Check the commit against
`git rev-parse HEAD`. Expand REQ-002, inspect its gates and compare its
paths with REQ-005, which has tests only. A release-wide gate can fail
while all mapped rows pass. The validator returns nonzero for partial
results. The renderer accepts a valid partial record but rejects stale or
contradictory inputs. A rendered report alone grants no approval.

Keep the whole bundle in a trusted location before removing the worktree.
Review raw logs for sensitive content. The [staged workflow](../verification/replay/independent-formal.yml)
still requires independent human approval for activation. See
[ADR-0003](adr/0003-proof-evidence.md) and the [measured walkthrough](evidence/proof-audit.md).

When finished, copy the reports you want to keep outside the worktree.
Use the shell where you set `project` and `lab`. Git removes the ignored
build products and reports along with the checkout.

```bash
deactivate
cd "$project"
git worktree remove "$lab/project"
```

The virtual environment and optional checker checkout remain under `$lab`
for reuse. Remove them when no longer needed.

## What was observed in the authoring workspace?

The dependency-free Java 21 baseline passed, including both in-process and HTTP concurrency tests. See [initial evidence](evidence/initial-java-run.json) for the authoring workspace's observed controlled results; subsequent runs produce reports/experiments.json. The subsequent Java 21 CI baseline completed both [Java quality gates](https://github.com/stephanj/proof-driven-development/actions/runs/51922879109) (7 tests, 4/4 PIT mutants killed) and [formal verification](https://github.com/stephanj/proof-driven-development/actions/runs/51922879029), including all expected defect outcomes. The subsequent [Java 27 CI baseline](https://github.com/stephanj/proof-driven-development/actions/runs/51923296274) on Temurin 27.0.1.1 also passed all seven tests and killed 4/4 PIT mutants, and [formal verification](https://github.com/stephanj/proof-driven-development/actions/runs/51923296284) reproduced all five experiment outcomes. The Java 21 OpenJML verification toolchain remains separate from the Java 27 application runtime.

## References

[Lean language reference](https://lean-lang.org/doc/reference/latest/) · [OpenJML tutorial](https://www.openjml.org/tutorial/Introduction) · [PIT Maven integration](https://pitest.org/quickstart/maven/) · [ArchUnit](https://www.archunit.org/) · [jqwik](https://jqwik.net/) · [Checkstyle Maven plugin](https://maven.apache.org/plugins/maven-checkstyle-plugin/)
