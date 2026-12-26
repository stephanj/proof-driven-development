# Proof-Driven Development — Devoxx Java Lab

A runnable experiment asking: **can deductive verification detect a requirement violation that a realistic finite test suite misses?** This fictional Devoxx service accepts ticket reservations until its capacity is exhausted.

**Not the actual Devoxx registration system**, not a production-ready solution, and no regulatory-compliance guarantee.

## Step 0 — prerequisites

- Java 27 JDK (the quick checks can also use Java 27's compiler module), Bash, Python 3. The checks in `scripts/java` do the same work without Python.
- Maven 3.9+ (for JUnit, jqwik, ArchUnit, Checkstyle, SpotBugs and PIT).
- Lean via [elan](https://lean-lang.org/install/) (the repository pins Lean 4.19.0).
- [OpenJML](https://www.openjml.org/tutorial/Installation), 21.x (bundled Java 21 verification toolchain; the pure policy remains Java 21 source-compatible): download the matching OS release from [OpenJML releases](https://github.com/OpenJML/OpenJML/releases) and make its executable available on PATH.
- Use a supported Mac/Linux installation; if OpenJML has no package for your host, use a supported Linux VM. Record tool versions.

## Step 1 — Freeze the requirements first

Read `docs/SPEC.md` before reading code. Review and approve it, the ADR, the Lean theorem statements and JML contracts. REQ-001..003 are the mathematical domain properties; REQ-007 is covered by a JML constructor contract and a test; REQ-004..006 are application/architecture rules tested separately. The three backlog tasks describe acceptance criteria.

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

The runner makes a fresh disposable copy per experiment, changes exactly one implementation or model expression, preserves all contracts, runs the gates and writes honest results and input hashes to `reports/experiments.json`. A nonzero exit counts as FAIL only when it is a recognised rejection; anything else is ERROR. A tool missing or failed on the baseline makes that gate unavailable as evidence. Run without `--require-formal` to explore Java-only checks, but that is not full verification.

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

## Step 8 — Evaluate, then publish

Measure gate outcomes, test/mutation score, duration, and manual intervention. Commit the frozen specification and source before the experiment. Inspect counterexample logs. Publish actual observed evidence (not predicted PASS/FAIL), limitations and scope.

## What was observed in the authoring workspace?

The dependency-free Java 21 baseline passed, including both in-process and HTTP concurrency tests. See [initial evidence](evidence/initial-java-run.json) for the authoring workspace's observed controlled results; subsequent runs produce reports/experiments.json. The subsequent Java 21 CI baseline completed both [Java quality gates](https://github.com/stephanj/proof-driven-development/actions/runs/51922879109) (7 tests, 4/4 PIT mutants killed) and [formal verification](https://github.com/stephanj/proof-driven-development/actions/runs/51922879029), including all expected defect outcomes. The subsequent [Java 27 CI baseline](https://github.com/stephanj/proof-driven-development/actions/runs/51923296274) on Temurin 27.0.1.1 also passed all seven tests and killed 4/4 PIT mutants, and [formal verification](https://github.com/stephanj/proof-driven-development/actions/runs/51923296284) reproduced all five experiment outcomes. The Java 21 OpenJML verification toolchain remains separate from the Java 27 application runtime.

## References

[Lean language reference](https://lean-lang.org/doc/reference/latest/) · [OpenJML tutorial](https://www.openjml.org/tutorial/Introduction) · [PIT Maven integration](https://pitest.org/quickstart/maven/) · [ArchUnit](https://www.archunit.org/) · [jqwik](https://jqwik.net/) · [Checkstyle Maven plugin](https://maven.apache.org/plugins/maven-checkstyle-plugin/)
