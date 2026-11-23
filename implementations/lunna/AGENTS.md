# lunna, for an agent

You are writing lunna. Everything you need is on this page.

Run: `python3 implementations/lunna/lunna.py test <file-or-folder> --json`
Try: `python3 implementations/lunna/lunna.py eval '<expression>' --use <file.lunna> --json`

Rules of the language
- Values never change. Functions have no side effects. There is no I/O.
- `==` compares structure. `nan == nan` is true, `1 == 1.0` is true, `true == 1` is false.
- `<` and `compare` are one total order: NaN after every number, text by code point.
- Whole numbers are exact at any size. `/` by zero is an error.
- `&&`, `||`, `!` and `if` take only `true` or `false`.
- A file is a list of declarations: `use name` (a file in this folder or a level folder beside it), `let x = e`, `fn f(a, b) = e`,
  `test "name" = e`, `law name(x: Type) = e` optionally followed by `proved "LeanTheorem"`.
- Lambdas: `x => e`, `(a, b) => e`, `() => e`. Functions are not curried automatically.
- Law types: Int, Num, Bool, Str, List, Any, Fn (number to number), Fn2, Pred (number to boolean).

How to work
1. Write the function and at least one `law` that says what must always hold.
2. Run with `--json`. If `ok` is false, read `failures[].counterexample`: it names the exact
   values that break the law. Fix the code or the law, and run again.
3. Cite a Lean theorem with `proved` only if it exists in `proofs/lean/Uncode`; the runner checks.
4. A step budget error means the code does not end: look for recursion with no base case.
