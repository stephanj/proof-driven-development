# Software Bill of Proofs v1

The [schema](../sbop.schema.json) describes one commit of the fictional ticket
lab. Each of the seven requirements lists applicable gate IDs. Follow these
IDs into `gates` for the status, log and SHA-256 evidence map. All paths are
relative to the bundle directory. The freeze, PIT and both defect campaigns
also apply to the release as a whole.

## Generate and check

Use a clean checkout of the intended revision, Python 3.11+, Git, Java 27,
Maven, the [graph tools](../graph/README.md), pinned Lean and OpenJML releases,
and the [same-kernel replay executable](../replay/README.md). Install Python
dependencies in a virtual environment outside the checkout. The generator
runs the project's checks again and can take several minutes.

```bash
python3 -m pip install -r verification/sbop/requirements.txt
python3 -m unittest discover -s verification/sbop
python3 verification/sbop/generate.py
python3 verification/sbop/generate.py --validate reports/sbop
```

Generation replaces `reports/sbop/`. Archive the entire directory, including
`sbop.json`, `context.json`, receipts, logs and raw evidence. Validate an
extracted artifact on the same clean Git revision. Validation checks the
schema, recomputes input and output hashes and reconstructs the manifest
from receipts. It needs no Java, Lean or network connection. Do not mix
files from different runs. The run ID prevents accidental mixing, even on
the same commit. Hashes detect changes relative to the record. Trust in
the producer and artifact storage still matters. These records are unsigned.
Use trusted code and environments because generation executes repository code.

## Interpret results

- `PASS` means every required gate succeeded within the scope below.
- `FAIL` records a recognized rejection or an unexpected defect outcome.
- `ERROR` records infrastructure faults, unrecognized failures or inconsistent
  success evidence. A failed JVM launch cannot count as a killed mutant.
- `NOT_RUN` records a missing prerequisite or blocked check. The optional
  second kernel is always reported separately and never counted as a pass.

The summary prioritizes ERROR, FAIL, NOT_RUN and PASS in that order. Both
commands return nonzero for partial or rejected bundles. Inspect individual
gates even when the summary is ERROR. A missing gate, stale commit, modified
log or inconsistent summary invalidates the record. A valid partial record
keeps the original diagnostics. The synthetic passing test exercises the
format and aggregation only. It cannot certify a release.

The collector uses a fresh detached worktree, so ignored build products cannot
supply a prior result. It checks the approved freeze before other gates.
Lean model proofs, same-kernel replay, OpenJML source contracts, sampled
oracle comparisons and runtime tests have separate scopes. The graph and
`WHAT_IF reserve` impact paths show dependencies for this commit. No prior
revision is assumed. The lean4checker binary is identified by its hash.
The mutation and experiment matrices retain expected rejections separately
from unexpected failures.

REQ-001 through REQ-003 have sequential Lean proofs. REQ-004 through REQ-006
rely on runtime or architecture checks. REQ-007 has a constructor contract
and tests. No theorem connects Java source or bytecode to Lean. No claim
extends to production or distributed concurrency.

## CI activation

The [staged workflow](../replay/independent-formal.yml) uploads
`sbop-v1-<commit>` even when collection returns a nonzero result. If setup
cannot start the generator, no valid record exists and upload must fail
for a missing bundle. Activation requires the independent human review
described in the [replay instructions](../replay/README.md#activating-ci).
The current GitHub workflows continue to publish their own evidence only.

## Offline verification dashboard

After generation, run the renderer from the same clean checkout. It accepts
a valid partial bundle even when generation returned a nonzero gate result.

```bash
python3 verification/sbop/dashboard.py
# Or specify a downloaded bundle directory
python3 verification/sbop/dashboard.py /path/to/extracted-bundle
```

Open `dashboard.html` in the bundle directory. The file embeds its styles
and escaped console logs and needs no network access or JavaScript. Expand
any requirement to inspect the applicable tests, theorem names, contracts,
dependency paths and linked logs. Gate counts exclude the optional second
kernel. Each row uses the same outcome priority as the release, limited to
that row's mapped gates. A release-wide check such as PIT can therefore fail
even when all seven rows pass.

The renderer checks the manifest, commit, evidence hashes and summary before
writing. It removes any previous dashboard on rejection. A successful render
means the report was generated. Read the release status for the gate outcome.
The renderer masks common password, token and authorization assignments
after checking the original log hashes. Review the report before sharing
because other sensitive content can remain. The raw bundle retains the
original logs. Use the original
bundle for independent validation. The staged workflow includes the HTML
in the SBOP artifact once approved and activated.
