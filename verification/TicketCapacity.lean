import Lean

-- REQ-001 through REQ-003: one atomic reservation attempt in a
-- natural-number model. Java's int range is covered separately by JML.
def reserve (registered capacity : Nat) : Nat :=
  if registered < capacity then registered + 1 else registered

-- REQ-001: a valid state cannot overbook the event.
theorem no_overbooking (registered capacity : Nat)
    (h : registered ≤ capacity) :
    reserve registered capacity ≤ capacity := by
  unfold reserve
  split <;> omega

-- REQ-002: an available ticket increases the count by exactly one.
theorem accepts_when_available (registered capacity : Nat)
    (h : registered < capacity) :
    reserve registered capacity = registered + 1 := by
  simp [reserve, h]

-- REQ-003: a sold-out event does not change the count.
theorem sold_out_unchanged (capacity : Nat) :
    reserve capacity capacity = capacity := by
  simp [reserve]

-- Extra invariant: we cannot decrement the count.
theorem monotonic (registered capacity : Nat) :
    registered ≤ reserve registered capacity := by
  unfold reserve
  split <;> omega

-- The count after a number of attempts, one after another, on an empty event.
def registeredAfter (capacity : Nat) : Nat → Nat
  | 0 => 0
  | attempts + 1 => reserve (registeredAfter capacity attempts) capacity

-- REQ-001 to REQ-003 over any number of serialized attempts: no seat is
-- oversold, and none is left empty while requests are refused.
theorem registered_after_attempts (capacity attempts : Nat) :
    registeredAfter capacity attempts = min attempts capacity := by
  induction attempts with
  | zero => simp [registeredAfter]
  | succ n ih =>
    simp only [registeredAfter, ih, reserve]
    split <;> omega

#print axioms no_overbooking
#print axioms accepts_when_available
#print axioms sold_out_unchanged
#print axioms monotonic
#print axioms registered_after_attempts
