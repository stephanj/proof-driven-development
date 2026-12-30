# Independent reservation reviews

Use a trusted Git checkout on a POSIX host with Java 27 and the
[proof graph prerequisites](../graph/README.md). Run from the repository root.
The default experiment uses no provider, account or API key.

```sh
python3 -m unittest discover -s verification/reviews -v
python3 verification/reviews/run.py
cat reports/reviews.json
```

The runner reviews **committed HEAD**. It checks the current freeze first,
then creates fresh detached worktrees at that commit. It exports a fresh
[impact report](../impact/README.md) for a hypothetical change to Lean
`reserve`. Both Java fixtures use the same Lean model, so this report scopes
the review without claiming that a Java edit changed a Lean theorem.

| Role | Responsibility |
| --- | --- |
| Implementation author | Develop Java code under the approved contracts outside this runner. |
| Proof author | Supply Lean proof bodies in a separate authoring session. |
| Codex | Compare the specification, Lean model and candidate Java method. |
| Claude Code | Independently search the five boundary vectors for a counterexample. |
| Human owner | Decide changes to assumptions and resolve discrepancies. Only an independent human can approve. |

Each reviewer packet comes from its own disposable worktree. The runner
checks the freeze there and removes the worktree before starting the CLI
in an empty directory. It supplies the specification, policy, Lean model,
impact paths and boundary inputs over stdin, withholding case labels,
expected outputs, checker logs and other reviews. No review response is
executed or applied. A reviewer can only report a discrepancy, no finding,
or an assumption requiring human attention. The runner never approves code.

## Reproduce the evidence

At the commit recorded in the report, rerun either command below. Each
invocation replaces the report. Omit `--case` to retain both cases together.

```sh
python3 verification/reviews/run.py --case baseline
python3 verification/reviews/run.py --case refuse-last
```

The [mutation harness](../mutations/README.md) compiles and executes the
Java policy. Java assertions and a Python comparison check the same outputs.
The control accepts seat 2,700. The mutant returns 2,699 instead of 2,700
and also refuses the last seat at maximum Java capacity. Both failures
violate REQ-002 while respecting REQ-001. The report saves concrete inputs,
expected and observed outputs, reproduction commands and prompt hashes.
The synthetic responses exercise the comparator and are labelled separately.
A reported defect must match a complete observed counterexample. Agreement
covers only the supplied vectors. Keep running the full verification suite.

## Optional live run

Only opt in if both providers may receive the packet contents and you have
trusted, authenticated Codex and Claude Code CLIs. Use clean CLI profiles
without hooks, plugins or external integrations. Codex uses a read-only
sandbox and Claude Code receives no tools. The temporary directories isolate
files for the experiment. They do not contain a malicious local executable.
Use an isolated host for untrusted tooling. Live calls may incur charges.

```sh
python3 verification/reviews/run.py --live --budget 6 --retries 1 --timeout 60
```

The shared budget counts CLI launches including retries (default 4, maximum
8), not tokens or currency. Configure provider spending limits separately.
Each call gets 1–180 seconds (default 60). The runner kills the process group
on timeout and allows at most one retry per review (default zero).
Valid findings are never retried. Missing CLIs, exhausted budgets and
unavailable CLI sessions are recorded as `NOT_RUN`. Invalid replies and
timeouts are errors. Review any disagreement or proposed assumption change
with a human before proceeding. Inspect the error and rerun after resolving
an incomplete run.

Exit zero means the fixture comparison succeeded (`FIXTURES_ONLY`) or all
requested live comparisons agreed (`COMPARED`). Missing live results in
opt-in mode, errors, disagreements and requests for human review exit 2.
Neither outcome grants approval or proves concurrency.
