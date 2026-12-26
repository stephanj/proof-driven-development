# Proof-Driven Development

**An experiment with Java, Lean 4, OpenJML and agentic engineering, set in a fictional Devoxx ticket registration system.**

What if AI coding agents had to provide independently checkable evidence that the critical properties of their software satisfy our requirements?

We're already increasingly using Spec-Driven Development (SDD): requirements, specifications, architecture decisions, backlog tasks, implementation and acceptance criteria. But for the most critical business rules, could we do more than ask an AI agent to generate an implementation and a suite of tests?

This repository explores **Proof-Driven Development (PDD)** as a complementary verification practice within SDD. It does not replace SDD, tests, static analysis, architecture validation or human review. Instead, it turns selected requirements into formal properties and adds independently checked proofs to the evidence required for a release.

> **SDD defines what to build. PDD provides stronger evidence that selected properties hold.**

This is a hands-on, reproducible experiment, not the actual Devoxx registration system and not a claim that the entire application has been mathematically verified.

## 1. SDD + PDD: requirements remain the source of truth

Traditional quality engineering starts with requirements, specifications, architecture and testable acceptance criteria. The proposal is to formalize critical, suitable properties **before** implementation, while retaining all traditional quality gates.

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "nodeSpacing": 25, "rankSpacing": 35}}}%%
flowchart TD
    R["Business and<br/>regulatory<br/>requirements"] --> S["Approved spec<br/>SPEC.md"]
    S --> B["Backlog tasks<br/>Acceptance<br/>criteria"]
    S --> A["Architecture<br/>decisions<br/>ADRs"]
    S --> F["Formal rules<br/>Lean + JML"]
    B --> I["Java<br/>implementation<br/>agent"]
    A --> I
    F --> I
    F --> P["Proof agent"]
    I --> Q["Traditional<br/>quality gates"]
    I --> V["OpenJML<br/>Java checks"]
    P --> L["Lean kernel<br/>model proofs"]
    Q --> E["Release<br/>evidence"]
    V --> E
    L --> E
    E --> H["Human review<br/>and release"]
    classDef pdd fill:#146b5d,stroke:#41d6a5,color:#ffffff,stroke-width:2px;
    class F,P,V,L pdd;
```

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

The full specification and assumptions live in [docs/SPEC.md](docs/SPEC.md). Only REQ-001 through REQ-003 are selected for formal verification in this lab; the others have conventional quality gates.

```mermaid
stateDiagram-v2
    state "Sold out" as SoldOut
    [*] --> Available: cap > count
    Available --> Available: reserve / +1
    Available --> SoldOut: last seat / +1
    SoldOut --> SoldOut: reserve / deny
    [*] --> SoldOut: cap = 0
```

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

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "nodeSpacing": 25, "rankSpacing": 35}}}%%
flowchart TD
    S["Approved<br/>requirements"] --> M["Lean model<br/>and theorems"]
    S --> C["JML contracts"]
    M --> K["Lean kernel"]
    C --> O["OpenJML ESC"]
    J["Java source"] --> O
    K --> P["Model proof<br/>evidence"]
    O --> I["Java contract<br/>evidence"]
    P --> R["Traceability<br/>review"]
    I --> R
    classDef pdd fill:#146b5d,stroke:#41d6a5,color:#ffffff,stroke-width:2px;
    class M,C,K,O,P,I pdd;
```

The two formal layers are complementary: Lean checks proofs about the mathematical model; OpenJML checks the Java source contracts. The correspondence between the two contracts is reviewed by humans in this lab, not mechanically proved. Neither checker proves the whole JVM, HTTP server or production database concurrency. The application builds and runs on Java 27; the pinned OpenJML 21.x release uses its own bundled Java 21 toolchain, so the isolated policy intentionally stays Java 21 source-compatible. This is Java source-contract verification, not verification of Java 27 bytecode or features.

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
| Mathematical model | Lean 4 | Selected invariants |
| Java implementation contracts | OpenJML | Selected pure method |
| Additional security gates | OpenGrep, Gitleaks, Trivy | Proposed extension; not implemented |
| Performance and browser testing | Gatling, Playwright | Proposed extension; no browser application in this lab |

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "nodeSpacing": 25, "rankSpacing": 35}}}%%
flowchart TD
    C["Code, contracts<br/>and tests"] --> S["Static and<br/>security<br/>analysis"]
    C --> T["Unit, property,<br/>integration<br/>and E2E tests"]
    S --> A["Architecture<br/>and concurrency<br/>tests"]
    T --> M["Mutation<br/>analysis"]
    C --> F["Lean model<br/>OpenJML<br/>contracts"]
    A --> G{"All gates<br/>pass?"}
    M --> G
    F --> G
    G -- "No" --> X["Investigate<br/>fix and re-run"]
    X --> C
    G -- "Yes" --> E["Retain evidence<br/>and review"]
    classDef pdd fill:#146b5d,stroke:#41d6a5,color:#ffffff,stroke-width:2px;
    class F pdd;
```

Testing detects concrete failures. Mutation testing assesses how effectively tests detect generated mutants. Deductive verification can establish a property across its specified input domain, subject to the model, assumptions and trusted verification tools.

## 5. Requirements-to-compliance traceability

Which requirements actually have evidence? We can connect each approved requirement with the backlog task, specification, implementation, theorems, tests and result for a particular commit.

| Requirement | Lean | Java contract | Other evidence |
| --- | --- | --- | --- |
| REQ-001 | no_overbooking | Bounds | Unit and property tests |
| REQ-002 | accepts_when_available | Exact increment | Unit and property tests |
| REQ-003 | sold_out_unchanged | Unchanged count | Unit and property tests |
| REQ-004 | Not proved | Not proved | Concurrency tests |
| REQ-005 | Not proved | Not proved | HTTP E2E |
| REQ-006 | Not proved | Not proved | ArchUnit |
| REQ-007 | Not proved | Not proved | Integration test |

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

This repository contains illustrative backlog task files and an ADR. It does not claim a live backlog.md or Groma integration.

## 7. A new agentic engineering pattern: the Proof-Driven Builder Loop

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "nodeSpacing": 25, "rankSpacing": 35}}}%%
flowchart TD
    H["Human approves<br/>spec and<br/>contracts"] --> I["Java<br/>coding agent"]
    H --> P["Verification<br/>proof agent"]
    I --> Q["Test and<br/>analyse"]
    P --> V["Independent<br/>verification"]
    Q --> D{"Required<br/>evidence<br/>satisfied?"}
    V --> D
    D -- "No" --> R["Diagnose<br/>refine code<br/>or proof"]
    R --> I
    R --> P
    D -- "Yes" --> E["Reviewed<br/>release<br/>evidence"]
    R -. "Spec change?" .-> H
    classDef pdd fill:#146b5d,stroke:#41d6a5,color:#ffffff,stroke-width:2px;
    class P,V pdd;
```

The most important rule: **an agent cannot weaken the approved specification, admit unfinished proofs, disable quality gates or remove a failing test merely to get a green build.**

The project [AGENTS.md](AGENTS.md) captures those guardrails. Independent review is necessary for requirements, formal theorem statements, unapproved assumptions, and gate configuration.

## 8. Testing the hypothesis instead of just talking about it

A reproducible project makes this an experiment rather than a claim.

We freeze our specification, run the baseline, and introduce one defect at a time in disposable copies. One deliberate defect overbooks **only** when capacity and the registered count both equal 123,456,789:

```java
if (registered == 123456789 && capacity == 123456789) {
    return registered + 1;
}
return registered < capacity ? registered + 1 : registered;
```

The current finite test suite does not sample this state. The original OpenJML contract, however, requires that a sold-out event never changes its count. The experiment is designed to check whether the formal verifier rejects that defect independently.

| Experiment (Java 21 and 27 CI) | Java checks (observed) | Lean (observed) | OpenJML (observed) |
| --- | --- | --- | --- |
| Correct baseline | PASS | PASS | PASS |
| Always increment, even sold out | FAIL | PASS (unchanged model) | FAIL |
| Deliberately untested edge | PASS | PASS (unchanged model) | FAIL |
| Always reject reservations | FAIL | PASS (unchanged model) | FAIL |
| Change only the Lean model | PASS (unchanged Java) | FAIL | PASS |

**Observed so far:** the dependency-free Java baseline passed 5,157 boundary transitions, 10,000 seeded property samples, 100 concurrent in-process reservation attempts and 40 concurrent HTTP requests for 16 tickets. The test suite also caught obvious incorrect implementations but missed the intentionally unsampled edge. See the [initial evidence](docs/evidence/initial-java-run.json).

**Measured CI baseline (Java 21, 26 December 2026):** the [Java quality-gate run](https://github.com/stephanj/proof-driven-development/actions/runs/51922879109) passed all seven tests and killed all four PIT mutants (100% for the isolated ticket policy). The [formal verification run](https://github.com/stephanj/proof-driven-development/actions/runs/51922879029) observed all outcomes shown in the table, including the hidden edge passing the sampled tests and being rejected by OpenJML. The broken Lean model also failed its proof check. **Java 27 rerun (Temurin 27.0.1.1, 26 December 2026):** the [Java quality-gate run](https://github.com/stephanj/proof-driven-development/actions/runs/51923296274) also passed all seven tests, including ArchUnit, and killed 4/4 PIT mutants (100%). The [formal verification run](https://github.com/stephanj/proof-driven-development/actions/runs/51923296284) observed the same outcomes for all five experiments. OpenJML retains its bundled Java 21 source-verification toolchain. Inspect the proof and solver logs to distinguish a verification rejection from an infrastructure error.

This engineered test case demonstrates the distinction between finite testing and formal contract coverage; it is not statistical proof that formal verification always outperforms tests. Once we know the counterexample, it belongs in the regression suite too.

### Run the experiment yourself

Requirements: Java 27 (latest GA as of December 2026), Maven, Python 3, Lean and OpenJML (bundled Java 21). The full walk-through includes setup instructions, a real HTTP demo, scripts, reproducible defects, and evidence collection: **[hands-on lab guide](docs/LAB.md)**.

```bash
./scripts/quick-check.sh
./scripts/serve.sh 2700 8080
# In another terminal: curl -i -X POST http://127.0.0.1:8080/tickets/reserve

# With all verification tools installed:
./scripts/verify-all.sh
python3 scripts/experiments.py --require-formal
```

The application is intentionally pure/in-memory at the policy boundary, bound to loopback, and single-JVM for inventory. It is not a production-ready registration service. The scripts fail closed when formal tools are missing; CI definitions provide separate Java and formal verification jobs.

### Conclusion

Spec-Driven Development sets the direction. Proof-Driven Development strengthens selected parts of the verification process. Static analysis, unit and integration tests, mutation tests, architectural checks, formal proofs and human review all remain complementary.

Formal verification has traditionally involved specialist expertise and significant effort. AI agents may make it substantially more accessible, while independent deterministic checkers reduce reliance on agent self-assessment.

**From Developer to Builder — with independently checkable evidence for critical software properties.**


## Appendix: Applying the same approach to C# and .NET

PDD is language-independent. The same SDD requirements, architecture decisions, traceability, independent proof review and traditional quality gates apply to .NET teams. This is a proposed C# variant; the executable project in this repository is Java, and the .NET example below has not been built or verified here.

### Equivalent quality gates

| Quality gate | Java in this lab | C# / .NET equivalent |
| --- | --- | --- |
| Compiler and static analysis | javac, SpotBugs | [Roslyn analyzers](https://learn.microsoft.com/en-us/dotnet/fundamentals/productivity/code-analysis), nullable analysis, warnings as errors; optionally Sonar |
| Formatting and linting | Checkstyle | [dotnet format](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-format), .editorconfig, StyleCop analyzers |
| Unit and integration tests | JUnit 5 | xUnit.net, NUnit or MSTest; ASP.NET Core integration tests |
| Property-based tests | jqwik | [FsCheck](https://fscheck.github.io/FsCheck/) |
| Real service and container integration | Java HTTP client / JUnit | HttpClient, ASP.NET Core test host, [Testcontainers for .NET](https://dotnet.testcontainers.org/) |
| Browser E2E | Playwright (proposed) | [Playwright for .NET](https://playwright.dev/dotnet/) |
| Architectural constraints | ArchUnit | [TNG ArchUnitNET](https://github.com/TNG/ArchUnitNET) |
| Mutation testing | PIT | [Stryker.NET](https://stryker-mutator.io/stryker-net/) |
| Security scanning | OpenGrep, Gitleaks, Trivy (proposed) | Same cross-platform gates; .NET dependency vulnerability auditing |
| Mathematical model | Lean 4 | Lean 4 |
| Implementation verification | JML + OpenJML (Java source) | [LeanCIL](https://github.com/NethermindEth/LeanCIL) (supported compiled .NET CIL) |

### Formal verification of .NET implementations with LeanCIL

The equivalent isolated C# booking policy could look like this:

```csharp
public static int Reserve(int registered, int capacity)
{
    return registered < capacity ? registered + 1 : registered;
}
```

The same approved REQ-001 through REQ-003 apply for every valid input: `0 <= registered <= capacity`; no negative counts or overbooking; accept one when space is available; preserve the count when sold out.

LeanCIL offers a different implementation-level verification route than the Java experiment. It extracts the compiled Common Intermediate Language (CIL) instructions from a .NET assembly, translates supported instructions to an explicit semantics in Lean, and checks the requested method property with the Lean kernel.

```mermaid
%%{init: {"flowchart": {"htmlLabels": false, "nodeSpacing": 25, "rankSpacing": 35}}}%%
flowchart TD
    S["Approved<br/>requirements"] --> P["Formal<br/>Lean contract"]
    S --> C["C# source"]
    C --> A["Compiled CIL<br/>assembly"]
    A --> E["LeanCIL<br/>extraction"]
    E --> M["Lean model<br/>of CIL"]
    P --> V["Lean kernel<br/>proof check"]
    M --> V
    A --> T[".NET tests<br/>quality gates"]
    V --> R["verified.json<br/>proof evidence"]
    R --> H["Traceability<br/>and review"]
    T --> H
    classDef pdd fill:#146b5d,stroke:#41d6a5,color:#ffffff,stroke-width:2px;
    class P,E,M,V,R pdd;
```

The colored nodes are the supplementary PDD verification steps. C# and .NET teams retain their established software quality practices.

The LeanCIL project documents extraction, proof replay, axiom checks and a `verified.json` report tied to the compiled assembly identity. Its documented setup currently pins Lean 4.35.0 and .NET SDK 11.0.100; use the versions in the chosen LeanCIL checkout, independently of this Java lab's Lean version.

### Proposed .NET hands-on experiment

1. Freeze the same requirements and C# method contract, including input bounds.
2. Build the isolated policy in a .NET assembly with warnings treated as errors.
3. Run formatting, unit, property, architecture, integration and mutation checks.
4. Use `leancil list` to identify the canonical method signature. Extract the actual compiled method with `leancil extract`, then check the corresponding reviewed Lean proof using `leancil verify`. Retain the report and assembly hash.
5. Introduce the same controlled defects in disposable copies, rebuild the assembly, extract it again, and require independent verification with the original contract.
6. Compare observed Java and .NET verification evidence without weakening requirements, disabling tests or changing the proof target to hide a failure.

An illustrative CI command sequence (assuming the appropriate local tools and test projects have been set up):

```bash
dotnet format --verify-no-changes
dotnet build -warnaserror
dotnet test
dotnet stryker
# Use LeanCIL's documented list, extract and verify commands
# with the actual assembly, canonical signature and reviewed proof.
```

As with OpenJML, the proof is only as meaningful as the approved property and its assumptions. LeanCIL's supported CIL subset is not the whole CLR/JIT: concurrency, garbage collection, floating-point arithmetic and arbitrary external calls are outside its documented guarantees or supported subset. It does not by itself establish the safety or compliance of the entire .NET application. Start with pure, critical business logic and keep integration and concurrency quality gates.

**The underlying idea is unchanged: SDD establishes the requirements; PDD supplements the existing quality pipeline with independently checkable proof evidence for selected properties.**


### References

- [Lean 4 documentation](https://lean-lang.org/doc/reference/latest/)
- [OpenJML deductive verification](https://www.openjml.org/tutorial/Introduction)
- [PIT mutation testing](https://pitest.org/quickstart/maven/)
- [ArchUnit](https://www.archunit.org/)
- [jqwik](https://jqwik.net/)
- [Checkstyle Maven plugin](https://maven.apache.org/plugins/maven-checkstyle-plugin/)
