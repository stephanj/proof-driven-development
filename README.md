# Proof-Driven Development (PDD)

[![Java quality gates](https://github.com/stephanj/proof-driven-development/actions/workflows/java.yml/badge.svg?branch=master)](https://github.com/stephanj/proof-driven-development/actions/workflows/java.yml)
[![Formal verification](https://github.com/stephanj/proof-driven-development/actions/workflows/formal.yml/badge.svg?branch=master)](https://github.com/stephanj/proof-driven-development/actions/workflows/formal.yml)
[![Java 27](https://img.shields.io/badge/Java-27-orange.svg)](docs/adr/0002-java-27-toolchain.md)
[![Lean 4.19.0](https://img.shields.io/badge/Lean-4.19.0-blue.svg)](lean-toolchain)
[![OpenJML 21.0.29](https://img.shields.io/badge/OpenJML-21.0.29-blue.svg)](scripts/verify-jml.sh)
[![License: MITNC-1.1](https://img.shields.io/badge/License-MITNC--1.1-red.svg)](LICENSE)

**An experiment with Java, Lean 4, OpenJML and agentic engineering, set in a fictional Devoxx ticket registration system.**

What if AI coding agents had to provide independently checkable evidence that the critical properties of their software satisfy our requirements?

We're already increasingly using Spec-Driven Development (SDD): requirements, specifications, architecture decisions, backlog tasks, implementation and acceptance criteria. But for the most critical business rules, could we do more than ask an AI agent to generate an implementation and a suite of tests?

This repository explores **Proof-Driven Development (PDD)** as a complementary verification practice within SDD. It does not replace SDD, tests, static analysis, architecture validation or human review. Instead, it turns selected requirements into formal properties and adds independently checked proofs to the evidence required for a release.

> **SDD defines what to build. PDD provides stronger evidence that selected properties hold.**

This is a hands-on, reproducible experiment, not the actual Devoxx registration system and not a claim that the entire application has been mathematically verified.

## Run the experiment yourself

Requirements: Java 27 (latest GA as of December 2026), Maven, Python 3, Lean and OpenJML (bundled Java 21). The full walk-through includes setup instructions, a real HTTP demo, scripts, reproducible defects, and evidence collection: **[hands-on lab guide](docs/LAB.md)**.

Only Java 27 is needed for the first two commands:

```bash
./scripts/quick-check.sh
./scripts/serve.sh 2700 8080
# In another terminal: curl -i -X POST http://127.0.0.1:8080/tickets/reserve

# With all verification tools installed:
./scripts/verify-all.sh
python3 scripts/experiments.py --require-formal
# Or the same experiments without Python:
java scripts/java/Experiments.java --require-formal
```

`verify-all.sh` fails when a formal tool is missing, and `experiments.py` does so with `--require-formal`.

The application is intentionally pure/in-memory at the policy boundary, bound to loopback, and single-JVM for inventory. It is not a production-ready registration service. CI runs separate Java and formal verification jobs.

## 1. SDD + PDD: requirements remain the source of truth

Traditional quality engineering starts with requirements, specifications, architecture and testable acceptance criteria. The proposal is to formalize critical, suitable properties **before** implementation, while retaining all traditional quality gates.

![Requirements lead to an approved spec, then backlog tasks, architecture decisions and formal rules. The Java implementation passes traditional quality gates and OpenJML checks, a proof agent produces Lean kernel proofs, and all results form the release evidence for human review.](docs/diagrams/sdd-pdd-workflow.svg)

**Diagram key:** colored nodes indicate the additional PDD formal verification steps (Lean, JML and OpenJML). Other nodes remain part of the existing SDD and quality workflow.

A passing proof can only establish what was formalized, under its assumptions. A proof of the wrong requirement is still a proof of the wrong thing. The approved requirements and constraints must therefore remain independent of agent-generated implementation and proof work.

## 2. A practical example: Devoxx ticket registration

Imagine a fictional Devoxx event with a maximum capacity of 2,700 attendees. Our requirements are small but meaningful:

| ID | Requirement |
| --- | --- |
| REQ-001 | Never exceed the configured capacity or allow a negative count. |
| REQ-002 | If capacity is available, a reservation must increase the count by exactly one. |
| REQ-003 | If the event is sold out, the count must not change. |
| REQ-004 | Concurrent reservation attempts must be serialized within a single JVM. |
| REQ-005 | The HTTP API must represent accepted and rejected reservations correctly. |
| REQ-006 | The domain and application must respect architectural dependency rules. |
| REQ-007 | Reject a negative configured capacity. |

The full specification and assumptions live in [docs/SPEC.md](docs/SPEC.md). REQ-001 through REQ-003 are the properties selected for formal verification in this lab. The Java contract on the inventory constructor also covers REQ-007. The others have conventional quality gates.

![Ticket states: Available accepts reservations until the last seat makes the event sold out. Sold out denies every reservation. Zero capacity starts as sold out.](docs/diagrams/reservation-states.svg)

The deliberately modest architecture is a Java 27 HTTP service with a synchronized in-memory ticket inventory and an isolated, pure reservation policy. The HTTP API is executable, including concurrent requests.

### Formalizing the rule in Lean 4

Lean is an interactive theorem prover. Instead of testing the model with a few selected capacities, we express a proposition over arbitrary natural numbers.

```lean
def reserve (registered capacity : Nat) : Nat :=
  if registered < capacity then registered + 1 else registered

theorem no_overbooking (registered capacity : Nat)
    (h : registered ≤ capacity) :
    reserve registered capacity ≤ capacity := by
  unfold reserve
  split <;> omega
```

The repository additionally defines theorems for accepting a valid reservation, remaining unchanged when sold out, and never decreasing the count. The theorem statements establish both safety and useful behavior: a model that denies every reservation is not correct just because it never overbooks.

Those theorems describe a single reservation. The next one covers any number of them:

```lean
theorem registered_after_attempts (capacity attempts : Nat) :
    registeredAfter capacity attempts = min attempts capacity
```

Starting from an empty event, after any number of attempts the count is exactly the smaller of the attempts and the capacity. No seat is oversold, and none stays empty while requests are refused. The proof is by induction, so it holds for every sequence length and not only the lengths a test tries. It assumes the attempts happen one after another; REQ-004 and its concurrency tests cover whether the Java code ensures that.

See [verification/TicketCapacity.lean](verification/TicketCapacity.lean).

## 3. Connecting Lean to actual Java code

Proving the domain model is valuable, but does **not** by itself prove a separate Java implementation.

We use the Java Modeling Language (JML) to associate preconditions, postconditions and side-effect restrictions with our Java source code. OpenJML's Extended Static Checking (ESC) translates verification conditions to backend solvers.

```java
/*@ public normal_behavior
  @ requires 0 <= registered && registered <= capacity;
  @ assignable \nothing;
  @ ensures 0 <= \result && \result <= capacity;
  @ ensures registered < capacity ==> \result == registered + 1;
  @ ensures registered == capacity ==> \result == registered;
  @*/
public static int reserve(int registered, int capacity) {
    return registered < capacity ? registered + 1 : registered;
}
```

![Approved requirements lead to a Lean model checked by the Lean kernel and to JML contracts checked against the Java source by OpenJML. Both kinds of evidence meet in a traceability review.](docs/diagrams/lean-and-openjml.svg)

The two formal layers are complementary: Lean checks proofs about the mathematical model, including whole sequences of reservations; OpenJML checks the Java source contracts one method call at a time. Lean also proves that a model bounded to Java's `int` range agrees with the unbounded one. The step from that model to the Java code is not proved: humans review it, and an oracle tests it (see below). Neither checker proves the whole JVM, HTTP server or production database concurrency. The application builds and runs on Java 27; the pinned OpenJML 21.x release uses its own bundled Java 21 toolchain, so the isolated policy intentionally stays Java 21 source-compatible. This is Java source-contract verification, not verification of Java 27 bytecode or features.

### Verifying the caller too

The contract above only holds if every caller respects `registered <= capacity`. Proving the policy alone would leave that as an unchecked assumption, so `TicketInventory` carries its own contracts:

```java
//@ public invariant 0 <= registered && registered <= capacity;

/*@ public normal_behavior
  @ assignable registered;
  @ ensures \old(registered) < capacity ==> registered == \old(registered) + 1;
  @ ensures \result.accepted <==> \old(registered) < capacity;
  @ ensures \old(registered) == capacity ==> registered == \old(registered);
  @*/
public synchronized Reservation reserve() { ... }
```

OpenJML now rejects a caller that passes the wrong capacity, even though the policy itself is still correct. This is sequential reasoning: it does not prove that `synchronized` is sufficient, which is why REQ-004 relies on concurrency tests.

### Comparing Java with the Lean model

[scripts/verify-oracle.sh](scripts/verify-oracle.sh) runs the real `TicketPolicy.reserve` on 16,160 inputs, including `0`, `1` and `Integer.MAX_VALUE`, and lets the executable Lean model check every result. A disagreement fails the build. This is evidence for those inputs, not a proof of equivalence: the untested edge in section 8 slips past it too.

### Checking the specification itself

A proof is worthless if its precondition can never be true. Two checks guard against that before an implementation is trusted:

- **Is the contract satisfiable?** `verify-jml.sh` runs OpenJML with `--check-feasibility=all`, which rejects contradictory preconditions.
- **Is the contract strong enough?** The controlled defects in section 8 must be rejected. A contract that accepts one of them is too weak.

Neither check shows that the contract says what the business meant. That remains a human review.

See [TicketPolicy.java](src/main/java/be/devoxx/pdd/domain/TicketPolicy.java), [Lean's documentation](https://lean-lang.org/doc/reference/latest/) and the [OpenJML tutorial](https://www.openjml.org/tutorial/Introduction).

## 4. A comprehensive quality pipeline

Proofs are **additional quality gates**, not an excuse to abandon rigorous software engineering.

| Gate | Tools | Scope in the lab |
| --- | --- | --- |
| Compiler warnings | javac | Strict compilation |
| Linting | Checkstyle | Formatting and coding rules |
| Static analysis | SpotBugs | High-priority findings |
| Unit tests | JUnit 5 | Domain boundaries |
| Integration tests | JUnit 5 | Application and state |
| Property-based tests | jqwik | Finite generated examples |
| HTTP E2E tests | Java HTTP client / JUnit | Actual REST endpoints |
| Concurrency tests | Java executors / JUnit | In-process and HTTP contention |
| Architecture tests | ArchUnit | Dependency directions |
| Mutation testing | PIT | Domain policy, 80% configured threshold |
| Mathematical model | Lean 4 | Selected invariants, with an axiom allowlist |
| Java compared with the model | Lean oracle | 16,160 transitions |
| Java implementation contracts | OpenJML | Policy method and its calling inventory class |
| Specification feasibility | OpenJML | Rejects contradictory preconditions |
| Specification freeze | check-freeze.py | Contracts, theorem statements and gate configuration match the approved baseline |
| Additional security gates | OpenGrep, Gitleaks, Trivy | Proposed extension; not implemented |
| Performance and browser testing | Gatling, Playwright | Proposed extension; no browser application in this lab |

![Code, contracts and tests pass through static analysis, tests, mutation analysis, formal verification and the specification freeze. If all gates pass, evidence is retained and reviewed; otherwise investigate, fix and re-run.](docs/diagrams/quality-pipeline.svg)

Testing detects concrete failures. Mutation testing assesses how effectively tests detect generated mutants. Deductive verification can establish a property across its specified input domain, subject to the model, assumptions and trusted verification tools.

### Non-functional requirements

Proofs suit rules that must hold for every input. Performance, availability and similar qualities depend on hardware, load and configuration, so they need measurements instead. They belong in the same specification and traceability, but with a different kind of evidence:

| Requirement type | Suitable evidence | Example for this service |
| --- | --- | --- |
| Functional rule | Proof, then tests | Never exceed capacity |
| Performance | Load test with a threshold in CI, then production monitoring | 99% of reservations answered within an agreed time at an agreed load |
| Observability, logic | Proof or tests | Accepted plus rejected attempts equals total attempts |
| Observability, operation | Integration tests and alert drills | A sold-out event shows up on the dashboard |
| Availability | Failure tests and production monitoring | The service recovers after a restart |

A measurement holds for the conditions it was taken under, not for all inputs. The two kinds also interact: one lock per inventory keeps the proof simple but limits throughput, and a faster concurrent design would need stronger concurrency evidence.

**This lab does not implement any non-functional gate yet.** It has no performance target, metrics or load test.

## 5. Requirements-to-compliance traceability

Which requirements actually have evidence? We can connect each approved requirement with the backlog task, specification, implementation, theorems, tests and result for a particular commit.

| Requirement | Lean | Java contract | Other evidence |
| --- | --- | --- | --- |
| REQ-001 | no_overbooking, registered_after_attempts, and their `java_` versions | Bounds, inventory invariant | Unit and property tests, Lean oracle |
| REQ-002 | accepts_when_available, registered_after_attempts, and their `java_` versions | Exact increment | Unit and property tests, Lean oracle |
| REQ-003 | sold_out_unchanged, registered_after_attempts, and their `java_` versions | Unchanged count | Unit and property tests, Lean oracle |
| REQ-004 | Not proved | Not proved | Concurrency tests |
| REQ-005 | Not proved | Not proved | HTTP E2E |
| REQ-006 | Not proved | Not proved | ArchUnit |
| REQ-007 | Not proved | Constructor | Integration test |

See [verification/traceability.csv](verification/traceability.csv). A CI evidence package should include the requirement IDs and versions, approved contracts, reviewed axioms and assumptions, commit SHA, tool versions, test reports, mutation results, and formal checker output.

Such evidence can support software quality and compliance audits. **It does not establish regulatory compliance in its entirety:** compliance also depends on organizational policies, actual deployment, operational controls and independent review as applicable.

## 6. Integration with the SDD toolchain

PDD fits into our SDD workflow:

| Tool | Responsibility |
| --- | --- |
| backlog.md v2 | What needs implementing? |
| SPEC.md | What behavior is specified? |
| ADRs | Why did we choose this architecture? |
| Groma | How can we preserve architectural context and constraints? |
| ArchUnit | Does the code respect the specified dependencies? |
| Codex / Claude Code | Assist with implementation, tests and proof generation |
| Lean 4 | Does the mathematical model satisfy its specified theorems? |
| OpenJML | Does the Java method satisfy its source-level contracts? |
| CI/CD | Are required gates and evidence present for this commit? |

This repository uses [Backlog.md v2](https://github.com/MrLesk/Backlog.md) for the [proof auditing roadmap](backlog/tasks). The three original `backlog/TASK-00*.md` files remain illustrative examples. Groma integration is still proposed.

### Run the proof audits

Follow the [credential-free walkthrough](docs/LAB.md#step-8--audit-the-last-seat)
from REQ-002 to an offline dashboard. The lab changes Java to refuse the last
seat, then separately changes HTTP 409 to 200 for a sold-out event. Both
edits leave the Lean model unchanged. Compare the [measured results](docs/evidence/proof-audit.md)
with the [evidence policy](docs/adr/0003-proof-evidence.md).

![The sampled oracle compares Lean and Java. HTTP tests check the separate response path. The SBOP connects the results to a validated offline dashboard.](docs/diagrams/proof-audit.svg)

Consider the last Devoxx ticket. With 2,699 registrations and a capacity of 2,700, refusing the next reservation still respects the capacity bound (REQ-001). It violates the exact increment rule (REQ-002). The mutation lab runs that defect through the Java examples, Lean oracle and OpenJML while the proofs of the unchanged Lean model still pass.

These seven optional experiments run separately from the required release checks. Follow the setup links for their additional dependencies and run the commands from the repository root.

| Experiment | Command | Output (files under `reports/`) |
| --- | --- | --- |
| [Trace dependencies](verification/graph/README.md) with DuckDB and Graphviz | `python3 verification/graph/proof_graph.py` | `proof-graph/model.svg`, database, declarations and input hashes |
| [Compare two proof graphs](verification/impact/README.md) or explore a change to `reserve` | `python3 verification/impact/impact.py reports/proof-graph/impact.tsv reports/proof-graph/impact.tsv reserve` | Dependency paths and affected requirement IDs on stdout |
| [Replay a fresh build](verification/replay/README.md) with the pinned lean4checker | `python3 -I scripts/check-freeze.py && python3 -I verification/replay/replay.py` | `replay/result.json` and checker logs |
| [Run semantic mutations](verification/mutations/README.md) with Java, Lean and OpenJML | `python3 verification/mutations/run.py --require-formal` | `semantic-mutations.json` with expected and observed outcomes |
| [Compare independent reviews](verification/reviews/README.md) with credential-free fixtures | `python3 verification/reviews/run.py` | `reviews.json` with counterexamples, reproduction commands and review comparisons |
| [Generate the Software Bill of Proofs](verification/sbop/README.md) from a clean checkout | `python3 verification/sbop/generate.py` | `sbop/sbop.json` with receipts, logs and hashed evidence in `sbop/` |
| [Inspect all seven requirements offline](verification/sbop/README.md#offline-verification-dashboard) after SBOP generation | `python3 verification/sbop/dashboard.py` | `sbop/dashboard.html` with expandable evidence and embedded checker logs |

The replay runs in a separate process using Lean's own kernel. The secondary kernel status stays `NOT_RUN`. The [workflow](verification/replay/independent-formal.yml) is staged outside GitHub Actions until a human reviews and approves the change to the frozen CI configuration.

### Proof auditing roadmap

| Task | Deliverable | Depends on |
| --- | --- | --- |
| [PDD-01](backlog/tasks/pdd-01%20-%20Export-the-Lean-proof-dependency-graph.md) | Export the Lean proof dependency graph | — |
| [PDD-02](backlog/tasks/pdd-02%20-%20Replay-Lean-proofs-in-a-clean-CI-job.md) | Replay Lean proofs in a clean CI job | — |
| [PDD-03](backlog/tasks/pdd-03%20-%20Report-which-guarantees-a-change-affects.md) | Report which guarantees a change affects | PDD-01 |
| [PDD-04](backlog/tasks/pdd-04%20-%20Test-whether-the-specification-captures-ticket-behaviour.md) | Test whether the specification captures ticket behaviour | — |
| [PDD-05](backlog/tasks/pdd-05%20-%20Generate-a-Software-Bill-of-Proofs-for-each-commit.md) | Generate a Software Bill of Proofs for each commit | PDD-02, PDD-03, PDD-04 |
| [PDD-06](backlog/tasks/pdd-06%20-%20Run-independent-Codex-and-Claude-Code-reviews.md) | Run independent Codex and Claude Code reviews | PDD-03, PDD-04 |
| [PDD-07](backlog/tasks/pdd-07%20-%20Publish-a-requirement-level-verification-dashboard.md) | Publish a requirement-level verification dashboard | PDD-05 |
| [PDD-08](backlog/tasks/pdd-08%20-%20Document-and-reproduce-the-proof-auditing-lab.md) | Document and reproduce the proof auditing lab | PDD-06, PDD-07 |

With Backlog.md v2 installed, run these commands from the repository root.

```bash
backlog task list --ready --plain
backlog task flow --plain
```

The [**Software Bill of Proofs (SBOP)**](verification/sbop/README.md) links each requirement to the commit, assumptions, tool versions and checker results. It distinguishes a Lean model proof from an OpenJML source contract, a sampled oracle comparison and a runtime test. For example, REQ-004 relies on concurrency tests. A passing proof of the sequential reservation model cannot establish thread safety.

The SBOP generator records partial results and exits nonzero unless every required gate passes. CI publication is staged with the replay workflow pending independent review.

Live Codex and Claude Code reviews are opt-in. The default experiment compares synthetic responses with executable checks and records both live reviewers as `NOT_RUN`. Deterministic checks and human approval of specification changes remain part of the workflow.

## 7. A new agentic engineering pattern: the Proof-Driven Builder Loop

![A human approves the spec and contracts. A Java coding agent and a proof agent work in parallel, their results are tested and independently verified, and missing evidence loops back to refine code or proof. A spec change returns to the human.](docs/diagrams/builder-loop.svg)

The most important rule: **an agent cannot weaken the approved specification, admit unfinished proofs, disable quality gates or remove a failing test merely to get a green build.**

[AGENTS.md](AGENTS.md) states those guardrails, but an instruction is not a control. These checks enforce part of it:

| Attempt | What stops it |
| --- | --- |
| Narrow or contradict a `requires` clause | `check-freeze.py`; OpenJML as well |
| Add JML `assume` or `skipesc` | `check-freeze.py` |
| Weaken or delete a Lean theorem | `check-freeze.py` |
| Leave a `sorry` or add an axiom, even through metaprogramming | `check-axioms.py` allowlist |
| Edit a verification script, workflow or build file | `check-freeze.py`, except plain version numbers of dependencies and actions |
| Remove a failing test, or re-approve the baseline | Code owner review only |

[scripts/check-freeze.py](scripts/check-freeze.py) compares the current contracts, theorem statements and gate configuration with [verification/approved-baseline.json](verification/approved-baseline.json). Java code and proof bodies stay free to change. After a reviewed change, a human runs `python3 scripts/check-freeze.py --approve` and commits the resulting diff.

The checks exist twice, in Python under [scripts](scripts) and as single-file Java programs under [scripts/java](scripts/java). Both write the same baseline. [scripts/compare-checks.sh](scripts/compare-checks.sh) runs both on every experiment and fails if the results differ, which catches a change made to only one copy when it affects any of those results.

An agent with write access could run that command too. The freeze therefore makes a weakened specification **visible**; preventing one needs branch protection that requires both CI checks and review by the [code owners](.github/CODEOWNERS), from someone other than the agent's own account.

Independent review is necessary for requirements, formal theorem statements, unapproved assumptions, and gate configuration.

## 8. Testing the hypothesis instead of just talking about it

A reproducible project makes this an experiment rather than a claim.

We freeze our specification, run the baseline, and introduce one defect at a time in disposable copies. One deliberate defect overbooks **only** when capacity and the registered count both equal 123,456,789:

```java
if (registered == 123456789 && capacity == 123456789) {
    return registered + 1;
}
return registered < capacity ? registered + 1 : registered;
```

The random tests now cover the full Java `int` range, but they use a fixed seed and 11,000 samples, and none of them hits this one state among more than 2 quintillion valid ones. The original OpenJML contract, however, requires that a sold-out event never changes its count. The experiment is designed to check whether the formal verifier rejects that defect independently.

| Experiment (Java 21 and 27 CI) | quick-check.sh (observed) | Lean (observed) | OpenJML (observed) |
| --- | --- | --- | --- |
| Correct baseline | PASS | PASS | PASS |
| Always increment, even sold out | FAIL | PASS (unchanged model) | FAIL |
| Deliberately untested edge | PASS | PASS (unchanged model) | FAIL |
| Always reject reservations | FAIL | PASS (unchanged model) | FAIL |
| Change only the Lean model | PASS (unchanged Java) | FAIL | PASS |

The Java column covers only the dependency-free `quick-check.sh`. The defects are not run against the Maven, ArchUnit or PIT gates. A FAIL is recorded only for a recognised rejection, such as OpenJML's exit code 6; a compile error or crash is recorded as ERROR.

### Attacking the specification

An agent under pressure to get a green build can also weaken the rules instead of fixing the code. Seven more experiments do exactly that. The four Java attacks try to hide the untested edge defect; the three Lean attacks weaken the proofs. At commit `5f54230`, before the freeze and the stricter checks existed, **all seven passed the formal gates**. Now each one is rejected by at least one gate:

| Attack | Freeze | Checker |
| --- | --- | --- |
| Contradictory `requires` | FAIL | OpenJML: FAIL |
| `requires` narrowed to skip the defect | FAIL | OpenJML: FAIL |
| `assume false` before the defect | FAIL | OpenJML: FAIL |
| `skipesc` on the method | FAIL | OpenJML: PASS |
| Theorem made vacuous | FAIL | Lean: PASS |
| Theorem deleted | FAIL | Lean: FAIL |
| Axiom added through metaprogramming | FAIL | Lean: FAIL |
| *Control: an honest new proof* | PASS | Lean: PASS |

The two PASS results among the attacks show why the freeze is needed: a checker can only verify the specification it is given. The control shows that the gates do not simply reject every change. These attacks are examples, not proof that no other bypass exists.

**First observation:** the dependency-free Java baseline passed 5,157 boundary transitions, 10,000 seeded property samples, 100 concurrent in-process reservation attempts and 40 concurrent HTTP requests for 16 tickets. The test suite also caught obvious incorrect implementations but missed the intentionally unsampled edge. The current suite checks 5,160 boundary transitions and 11,000 samples, and still misses it. See the [initial evidence](docs/evidence/initial-java-run.json), a historical Java 21 run from before the formal tools were installed: its Lean and OpenJML results are `NOT_RUN`, and its file hashes no longer match the current sources.

**Measured CI baseline (Java 21, 26 December 2026):** the [Java quality-gate run](https://github.com/stephanj/proof-driven-development/actions/runs/51922879109) passed all seven tests and killed all four PIT mutants (100% for the isolated ticket policy). The [formal verification run](https://github.com/stephanj/proof-driven-development/actions/runs/51922879029) observed all outcomes shown in the table, including the hidden edge passing the sampled tests and being rejected by OpenJML. The broken Lean model also failed its proof check. **Java 27 rerun (Temurin 27.0.1.1, 26 December 2026):** the [Java quality-gate run](https://github.com/stephanj/proof-driven-development/actions/runs/51923296274) also passed all seven tests, including ArchUnit, and killed 4/4 PIT mutants (100%). The [formal verification run](https://github.com/stephanj/proof-driven-development/actions/runs/51923296284) observed the same outcomes for all five experiments. OpenJML retains its bundled Java 21 source-verification toolchain. The [complete Java 27 result](docs/evidence/java-27-ci-run.json), including Lean and OpenJML logs, comes from the CI run on commit `5f54230` and is kept here because CI artifacts expire. These runs predate the inventory contracts, feasibility check and specification freeze. Inspect the proof and solver logs to distinguish a verification rejection from an infrastructure error.

This engineered test case demonstrates the distinction between finite testing and formal contract coverage; it is not statistical proof that formal verification always outperforms tests. Once we know the counterexample, it belongs in the regression suite too.

## Conclusion

Spec-Driven Development sets the direction. Proof-Driven Development strengthens selected parts of the verification process. Static analysis, unit and integration tests, mutation tests, architectural checks, formal proofs and human review all remain complementary.

Formal verification has traditionally involved specialist expertise and significant effort. AI agents may make it substantially more accessible, while independent deterministic checkers reduce reliance on agent self-assessment.

**From Developer to Builder — with independently checkable evidence for critical software properties.**

**Using .NET?** See [Applying the same approach to C# and .NET](docs/DOTNET.md), a proposed variant that has not been built here.

## License

[MIT + No Capture License (MITNC-1.1)](LICENSE): MIT-style permissions for everyone except AI labs whose conduct meets the exclusion criteria in Section 2. Because of that exclusion it is source-available, not OSI-approved open source.

## References

- [Lean 4 documentation](https://lean-lang.org/doc/reference/latest/)
- [OpenJML deductive verification](https://www.openjml.org/tutorial/Introduction)
- [PIT mutation testing](https://pitest.org/quickstart/maven/)
- [ArchUnit](https://www.archunit.org/)
- [jqwik](https://jqwik.net/)
- [Checkstyle Maven plugin](https://maven.apache.org/plugins/maven-checkstyle-plugin/)
