import Uncode
import Lean

/-!
# Audit: what every theorem in the library rests on

Run with `lake env lean Audit.lean` (the test runner does). It walks every theorem in the
`Uncode` namespace and collects the axioms its proof depends on. Lean's three standard axioms
are allowed: `propext`, `Classical.choice`, `Quot.sound`. Anything else fails, in particular
`sorryAx`, which is what a skipped proof leaves behind.
-/

open Lean Elab Command in
run_cmd do
  let env ← getEnv
  let allowed : List Name := [``propext, ``Classical.choice, ``Quot.sound]
  let mut theorems : Nat := 0
  let mut axiomFree : Nat := 0
  let mut bad : Array (Name × Name) := #[]
  for (n, ci) in env.constants.toList do
    if (`Uncode).isPrefixOf n && !n.isInternal then
      if let .thmInfo _ := ci then
        theorems := theorems + 1
        let axs ← liftCoreM (collectAxioms n)
        if axs.isEmpty then axiomFree := axiomFree + 1
        for a in axs do
          if !allowed.contains a then bad := bad.push (n, a)
  if bad.isEmpty then
    logInfo m!"audit ok: {theorems} theorems in Uncode (the ones written by hand and the ones Lean derives from definitions), {axiomFree} of them need no axiom at all, the rest only propext, Classical.choice or Quot.sound"
  else
    throwError m!"audit failed: {bad.size} uses of other axioms, first: {bad[0]!}"
