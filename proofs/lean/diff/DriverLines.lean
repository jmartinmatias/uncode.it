/-!
What the drivers in this folder share: reading cases, one per line, and answering each with one
line. A driver's `main` is `eachLine runCase`. Not a proof, and not part of the library `Uncode`.
-/

/-- The words of `s` between `sep`, empty ones left out. -/
def words (s : String) (sep : String := " ") : List String := (s.splitOn sep).filter (· ≠ "")

/-- Numbers written `1.2.3`, or `-` for none. -/
def nums (s : String) : List Nat := if s = "-" then [] else (words s ".").filterMap String.toNat?

/-- Answer every line of standard input with one line. -/
partial def eachLine (answer : String → String) : IO Unit := do
  let line ← (← IO.getStdin).getLine
  if line.isEmpty then return
  (← IO.getStdout).putStrLn (answer (String.ofList (line.toList.filter (· ≠ '\n'))))
  eachLine answer
