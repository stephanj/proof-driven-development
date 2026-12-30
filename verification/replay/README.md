# Clean Lean replay (PDD-02)

Run from a Git checkout with Python 3, Lean 4.19.0 and the
[matching lean4checker revision](https://github.com/leanprover/lean4checker/tree/e11f65c651edd58d68ba260015d2bfde5102cd7f).
The [staged workflow](independent-formal.yml) pins both source archives by SHA-256.
For a local build, run `lake build lean4checker` in a separate checkout of that revision.
Put its `.lake/build/bin` and the real Lean toolchain's `bin` on PATH. The runner
uses a temporary HOME, so resolve any elan shim first with `dirname "$(elan which lean)"`.

```bash
python3 -I scripts/check-freeze.py && python3 -I verification/replay/replay.py
cat reports/replay/result.json
```

The runner reads the approved statements and compiles only the reservation source in
a temporary directory. It replays the resulting module against Lean's standard
library in a separate process, then queries every approved theorem's axioms from
the newly built object. A weakened monotonicity statement must fail the frozen
statement comparison. A disposable theorem using a new axiom must specifically
fail the allowlist. Neither control alters the checkout.

The JSON result records the checked-out commit, local changes under verification and scripts, toolchain changes and input hashes. Use a clean
checkout for release evidence. Exit codes are 0 (PASS), 1 (policy FAIL),
2 (missing tool, NOT_RUN) and 3 (ERROR, including a failed compiler or replay
process). Check the corresponding logs for diagnostics. A failed replay process
alone does not establish a mathematical defect.

## Trust and compatibility

[lean4checker](https://github.com/leanprover/lean4checker#original-readme)
uses Lean's own kernel. The bundled `leanchecker` command starts with 4.28.0.
A separate implementation such as [Lean4Lean](https://github.com/digama0/lean4lean)
needs a compatible toolchain and reproducible positive and negative tests.
No such pin has been validated for this project, so `secondary_kernel` remains
`NOT_RUN` even after a successful same-kernel replay. This checks the selected
Lean module, not correspondence with Java. A fresh directory prevents reuse of
project outputs but does not sandbox arbitrary Lean code.

## Activating CI

The workflow also stages a separate [Software Bill of Proofs](../sbop/README.md) artifact. Review the additional tools and upload step before activation.

This workflow is staged outside GitHub Actions because the approved freeze covers
every file in `.github/`. An independent human reviewer must review the runner,
tool pins and workflow before activation. In a separate reviewed change, move
`verification/replay/independent-formal.yml` to
`.github/workflows/independent-formal.yml` and replace the staged link above.
The human maintainer then follows the baseline approval procedure in README
section 7, checks that the baseline diff contains only the intended changes,
and commits the workflow and approved baseline together. Require a successful
replay alongside the existing Java and formal jobs. Keep code-owner review for
`verification/` because the runner itself is outside the frozen directories.
