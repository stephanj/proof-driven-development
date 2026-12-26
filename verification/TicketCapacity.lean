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

#print axioms no_overbooking
#print axioms accepts_when_available
#print axioms sold_out_unchanged
#print axioms monotonic
