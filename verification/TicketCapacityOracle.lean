import TicketCapacity

private def parseNat (s : String) : Except String Nat :=
  match s.toNat? with
  | some n => .ok n
  | none => .error s!"invalid natural number: '{s}'"

private def toJavaInt (label : String) (n : Nat) : Except String JavaInt :=
  if h : n ≤ javaIntMax then
    .ok ⟨n, h⟩
  else
    .error s!"{label} exceeds javaIntMax ({javaIntMax}): {n}"

private def checkLine (lineNo : Nat) (line : String) : Except String Unit := do
  let parts := line.trim.splitOn " "
  match parts with
  | [rStr, cStr, javaStr] =>
    let rNat ← parseNat rStr
    let cNat ← parseNat cStr
    let javaOut ← parseNat javaStr
    let r ← toJavaInt "registered" rNat
    let c ← toJavaInt "capacity" cNat
    if r.val > c.val then
      throw s!"line {lineNo}: invalid precondition registered ({r.val}) > capacity ({c.val})"
    let leanBounded := (reserveJava r c).val
    let leanNat := reserve rNat cNat
    if leanBounded != leanNat then
      throw s!"line {lineNo}: Lean internal mismatch for ({rNat}, {cNat}): reserveJava={leanBounded}, reserve={leanNat}"
    if leanBounded != javaOut then
      throw s!"line {lineNo}: Java/Lean mismatch for ({rNat}, {cNat}): java={javaOut}, lean={leanBounded}"
    pure ()
  | _ =>
    throw s!"line {lineNo}: expected '<registered> <capacity> <javaResult>', got '{line}'"

def main : IO UInt32 := do
  let stdin ← IO.getStdin
  let mut lines : Array String := #[]
  repeat
    let line ← stdin.getLine
    if line.isEmpty then
      break
    if !line.trim.isEmpty then
      lines := lines.push line
  if lines.isEmpty then
    IO.eprintln "REJECTED: no oracle vectors provided on stdin"
    return 1
  let mut checked : Nat := 0
  for line in lines do
    checked := checked + 1
    match checkLine checked line with
    | .ok () => pure ()
    | .error msg =>
      IO.eprintln s!"REJECTED: {msg}"
      return 1
  IO.println s!"PASS: Lean oracle matched Java TicketPolicy.reserve on {checked} transitions"
  return 0
