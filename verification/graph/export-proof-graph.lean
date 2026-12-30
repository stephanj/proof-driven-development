import Lean
import TicketCapacity

/- Run via proof_graph.py. Walk checked declarations, following the edge kinds in
   Lean.Util.CollectAxioms (v4.19.0), retaining both type and value references. -/
open Lean

namespace ProofGraph

def references (info : ConstantInfo) : String × Array Name × Array Name :=
  let ty := info.type.getUsedConstants
  match info with
  | .thmInfo v    => ("theorem", ty, v.value.getUsedConstants)
  | .defnInfo v   => ("definition", ty, v.value.getUsedConstants)
  | .opaqueInfo v => ("opaque", ty, v.value.getUsedConstants)
  | .axiomInfo _  => ("axiom", ty, #[])
  | .quotInfo _   => ("quotient", #[], #[])
  | .ctorInfo _   => ("constructor", ty, #[])
  | .recInfo _    => ("recursor", ty, #[])
  | .inductInfo v => ("inductive", ty, v.ctors.toArray)

run_cmd do
  let env ← getEnv
  let some names ← IO.getEnv "PDD_GRAPH_ROOTS" | throwError "missing graph roots"
  let some output ← IO.getEnv "PDD_GRAPH_OUT" | throwError "missing output file"
  let roots := (names.splitOn ";").map String.toName
  let mut pending := roots.toArray
  let mut seen : NameSet := {}
  let mut rows : Array Json := #[]
  while !pending.isEmpty do
    let name := pending.back!
    pending := pending.pop
    if seen.contains name then continue
    seen := seen.insert name
    let some info := env.checked.get.find? name | throwError "unresolved declaration: {name}"
    let (kind, types, bodies) := references info
    if roots.contains name && kind != "theorem" then
      throwError "expected theorem: {name}"
    pending := pending ++ types ++ bodies
    let localDecl := env.getModuleIdxFor? name == env.getModuleIdxFor? `reserve
    -- Preserve changes to literals and proof terms even if direct dependencies stay the same.
    let term := if localDecl then toString (hash (info.type, info.value? true)) else ""
    rows := rows.push (Json.mkObj [
      ("name", toJson name.toString), ("kind", toJson kind),
      ("model", toJson localDecl), ("term", toJson term),
      ("type", toJson (types.map Name.toString)), ("body", toJson (bodies.map Name.toString))])
  IO.FS.writeFile output (toJson rows).compress

end ProofGraph
