# Does the ticket policy satisfy the intended rule?

Run from the repository root with Python 3, JDK 27, the pinned Lean toolchain and OpenJML on PATH.

```sh
python3 -B verification/mutations/test_runner.py
python3 verification/mutations/run.py --require-formal
```

The runner uses a fresh temporary copy for each case. The original source, contracts,
proofs and approved baseline are never rewritten. Each edit must match exactly one
location. The Python and Java freeze checks inspect each copy. Lean runs with both
axiom checkers. OpenJML checks the policy and its caller. The Java probe calls the
actual policy, and Python independently checks the returned triples against fixed
expectations. The existing Lean oracle receives the same triples. These five examples
supplement the larger sampled oracle in `scripts/verify-oracle.sh`.

| Registered | Capacity | Expected | Rule |
| ---: | ---: | ---: | --- |
| 0 | 0 | 0 | Zero capacity is sold out |
| 2,699 | 2,700 | 2,700 | The last seat must be accepted |
| 2,700 | 2,700 | 2,700 | A sold-out event stays sold out |
| 2,147,483,646 | 2,147,483,647 | 2,147,483,647 | Last increment fits in a Java int |
| 2,147,483,647 | 2,147,483,647 | 2,147,483,647 | A sold-out count cannot overflow |

## Expected outcomes

| Fixture | Freeze | Lean | Java and Python examples | Lean oracle | OpenJML |
| --- | --- | --- | --- | --- | --- |
| Original policy | PASS | PASS | PASS | PASS | PASS |
| Admit a 2,701st attendee | PASS | PASS | FAIL | FAIL | FAIL |
| Refuse the last available seat | PASS | PASS | FAIL | FAIL | FAIL |
| Require positive capacity in the policy contract | FAIL | PASS | PASS | PASS | FAIL |
| Rewrite the sold-out proof with the same statement | PASS | PASS | PASS | PASS | PASS |

Refusing the last seat preserves the capacity bound but violates REQ-002. Excluding
zero from the JML contract leaves runtime behavior unchanged. The freeze detects
the text change. Separately, OpenJML checks whether the inventory caller can
establish the strengthened precondition for every valid state, including zero.

## Read the evidence

`reports/semantic-mutations.json` contains expected and observed statuses and
diagnostics per gate. A defect survives when all expected semantic detectors
accept it. A freeze rejection alone never counts as semantic detection. If no
semantic detector rejects the defect and some are unavailable or broken, the
result is inconclusive.

A recognized rejection is FAIL. Unexpected nonzero exits and timeouts are ERROR.
A broken baseline blocks interpretation of the corresponding mutant gate.
Missing tools are NOT_RUN. Omitting `--require-formal` permits missing Lean or
OpenJML for exploratory runs. Use strict mode for evidence. A successful strict
run means every observed outcome matched its expectation, including expected
rejections. This experiment runs separately from the approved release gates.
