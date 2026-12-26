# ADR-0001 — isolate the pure policy and serialize reservation updates
Status: accepted for this fictional lab.

The Java domain policy is pure, with JML pre/postconditions matching the approved requirements. A separate Lean Nat model proves selected domain invariants. The application synchronizes reservation read/decision/write in one JVM. HTTP has no direct access to mutable state.

This enables narrow model proofs, Java source verification and independent integration/concurrency tests. A production service needs persistent storage, transactional consistency and additional verification. Any contract change requires independent human approval and re-running the full baseline and mutation experiments.
