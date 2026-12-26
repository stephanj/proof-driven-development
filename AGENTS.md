# Agent instructions for this experiment
- Freeze docs/SPEC.md, the formal theorem statements, JML contracts, traceability and quality gate configuration before implementation. Changes need independent human approval.
- Never run scripts/check-freeze.py or scripts/java/CheckFreeze.java with --approve, or edit verification/approved-baseline.json. If the freeze check fails, stop and ask a human.
- Do not use proof placeholders, unapproved axioms, disabled tests or relaxed gates to obtain a pass.
- Do not change the expected defect experiment outcomes in response to failures.
- Run ./scripts/verify-all.sh on provisioned systems and python3 scripts/experiments.py --require-formal.
- If tooling is missing, report NOT_RUN. Never report a proof as verified without a successful checker execution.
- Preserve the single-JVM/demo boundary; don't invent production guarantees.
