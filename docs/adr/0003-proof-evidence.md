# ADR-0003 — Keep proof evidence bound to one revision

## Context

The [policy decision](0001-domain-and-concurrency.md) separates the model,
Java and HTTP behavior. Reviewers need to identify the exact code, tools and
assumptions behind each result, particularly when some checks could not run.

## Decision implemented in the lab

Generate a [versioned SBOP](../../verification/sbop.schema.json) in a clean
checkout. Use one run ID and commit, hash tracked inputs and retain logs,
commands, return codes and hashes in the bundle. Reconstruct the manifest
from those records before rendering the [dashboard](../../verification/sbop/README.md#offline-verification-dashboard).
Reject missing evidence, mixed runs and changed files. Keep the original
outputs available even when a check fails.

The [traceability map](../../verification/traceability.csv) determines which
gates a row represents. Keep the model, Java source contracts, sampled
oracle and runtime tests distinct. Proof impact prioritizes review. Every
required gate still runs when its prerequisites are available. Only a
human can decide changes to business assumptions. Agent opinions remain
supplementary.

## Consequences

The release summary covers more than the seven mapped rows. For example,
a failed PIT launch is an infrastructure error even if every mapped test
passes. Preserve that run separately from a successful hosted run. The
optional second kernel has its own status outside the release aggregate.

A digest can expose altered files relative to the record. It cannot
authenticate an unsigned bundle, establish tool trust or prove that the
specification captures the business intent. Restrict access to raw logs
and review the producer and changes to the verifier independently.

Local generation and offline validation are implemented. The combined
[CI workflow](../../verification/replay/independent-formal.yml) awaits human
review under the frozen workflow policy. Publication remains pending.
