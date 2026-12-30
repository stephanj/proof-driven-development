# Last-seat audit · 30 December 2026

The [walkthrough](../LAB.md#step-8--audit-the-last-seat) was exercised on Linux
using clean detached worktrees at `4b9689e576af3112e7c9bd37548120ae2f39f9fb`,
the revision immediately before this documentation change. Standalone
checks and SBOP collection ran separately. This page summarizes observations.
Generate a fresh bundle for the commit under review.

## Environment

| Tool | Observed version or identity |
| --- | --- |
| Java / Maven | OpenJDK 27.0.1.1 / Maven 3.9.11 |
| OpenJML | 21.0.29 with its own verification toolchain |
| Lean | 4.19.0, x86_64 Linux, commit `6caaee842e94` |
| lean4checker | Source pin `e11f65c651edd58d68ba260015d2bfde5102cd7f`, executable SHA-256 `4265f596843b1f2e9cce8bcd0a3d2015f1f6dbe4ef578b40fc6489317e2eabf9` |
| Python / DuckDB / jsonschema | 3.12.16 / 1.4.4 / 4.26.0 |
| Graphviz | dot 2.42.4 |

## What failed when we changed one layer?

| Disposable change | Lean | OpenJML | Observation |
| --- | --- | --- | --- |
| Refuse the last available seat | PASS | FAIL | Java and Python boundary checks and the sampled Lean oracle rejected the output. At 2,699 of 2,700, Java returned 2,699. The same defect appeared at 2,147,483,646 of 2,147,483,647. |
| Return HTTP 200 on a sold-out POST | PASS | PASS | The Java policy and concurrency checks passed. The loopback assertion failed with `Expected 409, got 200`. |
| Overbook only at full capacity 123,456,789 | PASS | FAIL | The sampled Java tests passed. OpenJML rejected the implementation against the source contract. |

Both last-seat freeze checks passed because the Java defect preserved the
contract. Refusing a ticket preserves REQ-001 but violates REQ-002. In the
HTTP control even REQ-002 still holds. REQ-005 fails at the transport layer.
The unmodified two-seat server returned 201, 201 and 409 on three POSTs.
The final GET returned 200 with two registrations.

## Observed checks

- The baseline passed both freeze checks and seven Maven tests. Quick checks
  covered 5,160 boundary transitions and 11,000 seeded samples. The concurrent
  HTTP test accepted 16 of 40 requests. The oracle matched all 16,160 inputs.
- The graph contained 1,378 declarations and ten checked theorem axiom sets.
  Python and Java produced identical impact reports for `reserve`. The paths
  reached REQ-001 through REQ-003. The same-kernel replay passed and rejected
  both the weaker statement and the unapproved axiom.
- The semantic campaign matched all 40 expected outcomes, with zero survivors
  and zero inconclusive mutants. Expected failures count as successful detection.
- The offline review fixture agreed with executable checks on the control and
  mutant. Live Codex and Claude Code calls, a secondary kernel and the proposed
  .NET port were all `NOT_RUN`.
- All 36 controlled experiment outcomes matched their expectations.
- The audit regression suites passed 43 tests across graph export (4),
  impact (8), mutations (5), reviews (9) and SBOP/dashboard (17).

## Local and hosted results

The local aggregate script stopped at PIT with `Operation not permitted`.
The Lean, OpenJML and oracle checks were then run separately and passed.
For the same commit, the hosted [Java job](https://github.com/stephanj/proof-driven-development/actions/runs/52832987011)
passed including PIT, and the [formal job](https://github.com/stephanj/proof-driven-development/actions/runs/52832986915)
passed. These jobs do not publish the combined SBOP or dashboard. That
workflow awaits review of the frozen configuration.

The separate SBOP collection took 6 minutes 14 seconds of wall time on
this runner. It recorded 97 tracked input hashes, 11 passing gates and
one PIT error. Both generation and validation returned exit code 1.
The dashboard rendered the valid partial record with release status
`ERROR`. Offline Chromium displayed seven requirement rows and twelve
gates at widths of 375 and 1,200 pixels. Expanding REQ-001 and following
the model link opened the embedded log. No hosted result was substituted
for local evidence.
