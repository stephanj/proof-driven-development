# Applying the same approach to C# and .NET

PDD is language-independent. The same SDD requirements, architecture decisions, traceability, independent proof review and traditional quality gates apply to .NET teams. This is a proposed C# variant of the [Java lab](../README.md); the executable project in this repository is Java, and the .NET example below has not been built or verified here.

## Equivalent quality gates

| Quality gate | Java in this lab | C# / .NET equivalent |
| --- | --- | --- |
| Compiler and static analysis | javac, SpotBugs | [Roslyn analyzers](https://learn.microsoft.com/en-us/dotnet/fundamentals/productivity/code-analysis), nullable analysis, warnings as errors; optionally Sonar |
| Formatting and linting | Checkstyle | [dotnet format](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-format), .editorconfig, StyleCop analyzers |
| Unit and integration tests | JUnit 5 | xUnit.net, NUnit or MSTest; ASP.NET Core integration tests |
| Property-based tests | jqwik | [FsCheck](https://fscheck.github.io/FsCheck/) |
| Real service and container integration | Java HTTP client / JUnit | HttpClient, ASP.NET Core test host, [Testcontainers for .NET](https://dotnet.testcontainers.org/) |
| Browser E2E | Playwright (proposed) | [Playwright for .NET](https://github.com/microsoft/playwright-dotnet) |
| Architectural constraints | ArchUnit | [TNG ArchUnitNET](https://github.com/TNG/ArchUnitNET) |
| Mutation testing | PIT | [Stryker.NET](https://stryker-mutator.io/stryker-net/) |
| Security scanning | OpenGrep, Gitleaks, Trivy (proposed) | Same cross-platform gates; .NET dependency vulnerability auditing |
| Mathematical model | Lean 4 | Lean 4 |
| Implementation verification | JML + OpenJML (Java source) | [LeanCIL](https://github.com/NethermindEth/LeanCIL) (supported compiled .NET CIL) |

## Formal verification of .NET implementations with LeanCIL

The equivalent isolated C# booking policy could look like this:

```csharp
public static int Reserve(int registered, int capacity)
{
    return registered < capacity ? registered + 1 : registered;
}
```

The same approved REQ-001 through REQ-003 apply for every valid input: `0 <= registered <= capacity`; no negative counts or overbooking; accept one when space is available; preserve the count when sold out.

LeanCIL offers a different implementation-level verification route than the Java experiment. It extracts the compiled Common Intermediate Language (CIL) instructions from a .NET assembly, translates supported instructions to an explicit semantics in Lean, and checks the requested method property with the Lean kernel.

![Approved requirements lead to a Lean contract and C# source. LeanCIL extracts a Lean model from the compiled assembly, the Lean kernel checks the proof, and the result joins the .NET test results in a traceability review.](diagrams/dotnet-leancil.svg)

The colored nodes are the supplementary PDD verification steps. C# and .NET teams retain their established software quality practices.

The LeanCIL project documents extraction, proof replay, axiom checks and a `verified.json` report tied to the compiled assembly identity. Pin the LeanCIL revision and use the Lean and SDK versions specified by that checkout. Compatibility with the Java lab’s Lean 4.19.0 replay has not been established.

## What a .NET audit would need

All .NET results here are **NOT_RUN**. This repository has no executable C#
port, LeanCIL extraction, assembly proof, .NET CI job or .NET SBOP adapter.
The [Java walkthrough](LAB.md#trace-req-002) supplies a comparison case.

| Requirement | Proposed .NET evidence |
| --- | --- |
| REQ-002 | Pin the SDK, compiler options and assembly hash. Identify the exact Reserve method and check the increment property over supported CIL. Test the final seat and the maximum integer boundary. |
| REQ-004 | Test concurrent requests against the actual inventory implementation and document its storage boundary. |
| REQ-005 | Use HTTP integration tests for accepted and sold-out responses. Repeat the 409-to-200 defect independently of the policy. |

A future adapter would need to distinguish CIL evidence from Java source
contracts and expose unsupported instructions or missing tools explicitly.
The [v1 record](../verification/sbop.schema.json) requires Java gates.
Do not place a LeanCIL result in its OpenJML field or promote the
[Java measurements](evidence/proof-audit.md) to .NET results.

## Proposed .NET hands-on experiment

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
