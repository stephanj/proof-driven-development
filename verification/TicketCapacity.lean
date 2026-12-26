import Lean

-- REQ-001 through REQ-003: one atomic reservation attempt in a
-- natural-number model.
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

-- Maximum value of a signed 32-bit Java int (Integer.MAX_VALUE = 2^31 - 1).
def javaIntMax : Nat := 2147483647

-- Non-negative Java int (0 <= n <= Integer.MAX_VALUE), matching the JML domain.
abbrev JavaInt := { n : Nat // n ≤ javaIntMax }

-- Bounded transition matching Java's signed 32-bit int domain.
-- The subtype proof explicitly establishes that r.val + 1 never overflows
-- Integer.MAX_VALUE when r.val < c.val and c.val ≤ javaIntMax.
def reserveJava (r c : JavaInt) : JavaInt :=
  if h : r.val < c.val then
    ⟨r.val + 1, by have hc := c.property; omega⟩
  else
    r

-- The bounded Java int model agrees with the Nat model on every valid input.
theorem reserveJava_val_eq_reserve (r c : JavaInt) :
    (reserveJava r c).val = reserve r.val c.val := by
  unfold reserveJava reserve
  split <;> simp [*]

-- REQ-001 (Java int bounds): a valid state cannot overbook or overflow Integer.MAX_VALUE.
theorem java_no_overbooking (r c : JavaInt)
    (h_le : r.val ≤ c.val) :
    (reserveJava r c).val ≤ c.val ∧ (reserveJava r c).val ≤ javaIntMax := by
  refine ⟨?_, (reserveJava r c).property⟩
  rw [reserveJava_val_eq_reserve]
  exact no_overbooking r.val c.val h_le

-- REQ-002 (Java int bounds): an available ticket increases the count by 1 without overflow.
theorem java_accepts_when_available (r c : JavaInt)
    (h_lt : r.val < c.val) :
    (reserveJava r c).val = r.val + 1 := by
  rw [reserveJava_val_eq_reserve]
  exact accepts_when_available r.val c.val h_lt

-- REQ-003 (Java int bounds): a sold-out event (including Integer.MAX_VALUE) stays unchanged.
theorem java_sold_out_unchanged (c : JavaInt) :
    reserveJava c c = c := by
  apply Subtype.ext
  rw [reserveJava_val_eq_reserve]
  exact sold_out_unchanged c.val

-- Repeated serialized attempts in the bounded Java int domain.
def registeredAfterJava (c : JavaInt) : Nat → JavaInt
  | 0 => ⟨0, Nat.zero_le _⟩
  | attempts + 1 => reserveJava (registeredAfterJava c attempts) c

-- REQ-001 to REQ-003 over any number of serialized attempts within Java int bounds.
theorem java_registered_after_attempts (c : JavaInt) (attempts : Nat) :
    (registeredAfterJava c attempts).val = min attempts c.val := by
  induction attempts with
  | zero => simp [registeredAfterJava]
  | succ n ih =>
    simp only [registeredAfterJava, reserveJava_val_eq_reserve, ih, reserve]
    split <;> omega

#print axioms no_overbooking
#print axioms accepts_when_available
#print axioms sold_out_unchanged
#print axioms monotonic
#print axioms registered_after_attempts
#print axioms reserveJava_val_eq_reserve
#print axioms java_no_overbooking
#print axioms java_accepts_when_available
#print axioms java_sold_out_unchanged
#print axioms java_registered_after_attempts
