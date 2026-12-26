# Approved baseline for the Devoxx Proof-Driven Development lab

## Context
Fictional Devoxx 2,700-seat event; a real executable Java 27 HTTP demo, NOT the production Devoxx registration system.

## Preconditions
Capacity is a nonnegative Java int. The policy receives a count between zero and capacity inclusive.
Capacity is immutable during the demonstration. The application stores one inventory in one JVM.

| ID | Normative requirement | Verification |
| --- | --- | --- |
| REQ-001 | One valid reservation transition shall result in 0 <= registered <= capacity. | Lean no_overbooking, registered_after_attempts, java_no_overbooking, java_registered_after_attempts; Lean–Java oracle; JML bounds and inventory invariant; unit and property tests |
| REQ-002 | If registered < capacity, the transition shall increment the count by exactly 1. | Lean accepts_when_available, registered_after_attempts, java_accepts_when_available, java_registered_after_attempts; Lean–Java oracle; JML increment; unit and property tests |
| REQ-003 | If registered == capacity, the transition shall leave the count unchanged. | Lean sold_out_unchanged, registered_after_attempts, java_sold_out_unchanged, java_registered_after_attempts; Lean–Java oracle; JML unchanged; unit and property tests |
| REQ-004 | For a single JVM, concurrent reservation attempts must be serialized, with at most capacity accepted reservations. | synchronized inventory; concurrency test; HTTP tests |
| REQ-005 | POST /tickets/reserve returns 201 when accepted or 409 when sold out; GET /tickets returns the current count and capacity as JSON. | HTTP end-to-end checks |
| REQ-006 | The domain shall not depend on the application or HTTP packages; the application shall not depend on HTTP. | ArchUnit |
| REQ-007 | Negative configured capacity shall be rejected. | JML constructor contract; integration test |

REQ-001..003 are the selected formal properties. The JML contract on the inventory constructor also covers REQ-007. REQ-004..006 are covered by implementation design and tests, NOT formally proved. The input domain is Java int; Lean proves both the Nat model and a bounded JavaInt subtype (`0 <= n <= 2^31 - 1`) with an explicit equivalence theorem (`reserveJava_val_eq_reserve`), and CI cross-checks Java's `TicketPolicy.reserve` against Lean's executable oracle on the same boundary and property inputs (including `0`, `1`, and `Integer.MAX_VALUE`). No automated Java bytecode–Lean equivalence theorem exists here.

## Trust boundary
Policy proof does not verify general JVM behavior, HTTP, storage, distributed concurrency, authorization, privacy, payments, legal compliance or production deployment. In-memory data is lost on restart. The server binds to loopback only. No real attendee data is used.
