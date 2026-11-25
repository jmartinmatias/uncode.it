import Uncode

/-!
# Using the Uncode library from another project

Small results about one made-up service and one made-up agent, each proved with the library's
theorems and nothing else. This project is built on every push, so the library is known to be importable.
-/

namespace UsingUncode

open Uncode.L1 Uncode.L2

/-! ## Our retry policy: three attempts, whatever the error -/

/-- Whatever the work does, it is never tried a fourth time, and it is always tried once. -/
theorem three_attempts_at_most {α ε : Type} (outs : Nat → Except ε α) :
    1 ≤ (retryRun 3 (fun _ _ => true) outs).2 ∧ (retryRun 3 (fun _ _ => true) outs).2 ≤ 3 :=
  ⟨(retry_attempts_bounds 3 _ outs).1, (retry_attempts_bounds 3 _ outs).2 (by decide)⟩

/-! ## Our fetch: that retry policy, with a cache as the fallback -/

/-- If the first request succeeds, the cache is not consulted: the answer does not depend on it. -/
theorem cache_not_consulted_when_the_first_request_succeeds {α ε : Type}
    (outs : Nat → Except ε α) (cache : ε → Except ε α) (a : α) (h : outs 1 = .ok a) :
    fetchWithFallback 3 (fun _ _ => true) outs cache = .ok a :=
  fetcher_fallback_not_used_on_success 3 _ outs cache a
    (fetcher_first_success_is_the_answer 3 _ outs a h).1

/-! ## Our form: an amount must be positive and under the limit -/

def amountRules (limit : Nat) : List (VRule Nat String) :=
  [⟨fun x => decide (0 < x), fun _ => "must be positive"⟩,
   ⟨fun x => decide (x < limit), fun _ => "over the limit"⟩]

/-- Showing the user the first problem or all of them never disagrees on whether there is one. -/
theorem first_problem_and_all_problems_agree (limit x : Nat) :
    (validate ((amountRules limit).map ofRule) x).isOk = (validateAll (amountRules limit) x).isOk :=
  validator_modes_agree (amountRules limit) x

/-- A concrete case, computed by Lean: an amount of 0 under a limit of 100 gets exactly one message. -/
example : collect (amountRules 100) 0 = ["must be positive"] := by decide

/-! ## Our breaker: three failures in a row, and we stop calling -/

/-- From a fresh breaker, three failures in a row open it, whenever they happen. -/
theorem three_failures_open_the_breaker (succMax wait : Nat) (time : Nat → Nat) :
    (bFailures 3 succMax wait time 3 bStart).mode = .opened :=
  breaker_enough_failures_in_a_row_open_it 3 succMax wait time 3 bStart rfl rfl (by decide)

/-! ## Our agent: two tools at a time, and a payment tried at most three times -/

/-- Whatever the agent's worker is told, in whatever order, it never has more than two calls
running at once. -/
theorem never_more_than_two_at_once (evs : List Uncode.L3.WEvent) :
    (Uncode.L3.wRun 2 Uncode.L3.wNew evs).active ≤ 2 :=
  Uncode.L5.toolbox_never_more_than_the_limit_at_once 2 evs

/-- Our payment tool is given three tries. However often the agent calls it, and however often
the process dies on the way, the payment is attempted at most three times in all. -/
theorem a_payment_is_attempted_at_most_three_times (calls : List Uncode.L4.KTry)
    (h : ∀ e ∈ calls, Uncode.L4.kLimit e ≤ 3) :
    (Uncode.L4.kRunTries (Uncode.L4.KState.allowed, 0) calls).2 ≤ 3 :=
  Uncode.L5.toolbox_call_repeated_stays_within_the_tries 3 (by decide) _ calls h

/-- A payment that is still waiting for its approval is never made, however often it is called. -/
theorem a_waiting_payment_is_never_made (acts : List (Nat × (Nat → Except Unit Unit) × Bool)) :
    Uncode.L4.kRunTries (Uncode.L4.KState.waiting, 0)
        (acts.map (fun a => Uncode.L4.KTry.act a.1 a.2.1 a.2.2)) = (Uncode.L4.KState.waiting, 0) :=
  Uncode.L5.toolbox_not_allowed_never_runs _ 0 (by decide) acts

end UsingUncode
