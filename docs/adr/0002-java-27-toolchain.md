# ADR-0002 — Run the lab on the latest GA Java

Status: accepted for this fictional lab.

Use Java 27 (GA September 2026) for the application, Maven build, runtime tests, and CI. Java 25 is the current LTS; this experimental lab opts into the newer GA release.

Update bytecode-aware quality tools to ArchUnit 1.5.1, SpotBugs Maven plugin 4.10.5.0, and PIT 1.31.1. The quality requirements, mutation threshold, tests, and formal properties remain unchanged.

OpenJML 21.0.29 retains its bundled Java 21 verification toolchain, and the isolated Java policy must stay Java 21 source-compatible. Lean still proves its mathematical model. Neither formal checker is claimed to verify Java 27 bytecode or Java 27-specific language/runtime behavior. The full operating-system and runtime claims remain limited to the tested demo.

The historical Java 21 CI evidence remains valid for that baseline; repeat both Java and formal workflows on the Java 27 build before claiming new results.
