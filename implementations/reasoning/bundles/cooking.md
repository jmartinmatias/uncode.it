---
reviewed: 2026-03-28
---

# Reasoning Bundle: Cooking
**Patterns:** 10 | **Token cost:** ~800 | **Use when:** Reasoning about cooking decisions, recipe adaptation, ingredient substitution, meal planning, or any culinary problem.
**Invoke syntax:** `<pattern-id>(param=value, ...)` — returns Ok(result) | Err(reason)
---

## COOKING PATTERN: recipe [cooking, pipe]
**Invoke:** `recipe(dish goal + available ingredients + constraints)`
**Contract:** pipe(mise-en-place → prep → cook → finish → plate); each step transforms the previous output → completed dish or the step where the pipeline failed with reason.
**Composes:** pipe, timeout, guard, try-catch. **Antidote:** mise-en-place.
---

## COOKING PATTERN: mise-en-place [cooking, split]
**Invoke:** `mise-en-place(recipe + available prep time + number of hands)`
**Contract:** split recipe into independent prep tasks; identify dependencies; parallelize → organized set of prepped components ready for assembly, OR the blocking dependency to resolve first.
**Composes:** split, join, pipe. **Antidote:** recipe.
---

## COOKING PATTERN: scale [cooking, map]
**Invoke:** `scale(recipe + target serving count)`
**Contract:** map(ingredients, multiply_by_ratio); flag non-linear ingredients (spices, leavening) → scaled ingredient list + adjusted timing notes.
**Composes:** map, ratio, guard. **Antidote:** ratio.
---

## COOKING PATTERN: substitute [cooking, fallback]
**Invoke:** `substitute(recipe + missing ingredient + available pantry)`
**Contract:** fallback through alternatives checked against the ingredient's role in the dish → modified recipe with substitute + impact note, OR Err(no adequate substitute — dish intent lost).
**Composes:** fallback, result, flavor-profile. **Antidote:** technique.
---

## COOKING PATTERN: season [cooking, retry]
**Invoke:** `season(dish in progress + target flavor balance)`
**Contract:** retry(taste → identify_imbalance → adjust_minimally) until balanced or over-corrected → balanced dish OR Err(over-seasoned — cannot recover).
**Composes:** retry, guard, tap. **Antidote:** ratio.
---

## COOKING PATTERN: timing [cooking, join]
**Invoke:** `timing(multiple dishes + shared target service time)`
**Contract:** join dish timelines working backwards from service time; classify hold vs no-hold → synchronized meal where everything is ready together, OR the dish that caused the delay.
**Composes:** join, defer, timeout. **Antidote:** recipe.
---

## COOKING PATTERN: flavor-profile [cooking, reduce]
**Invoke:** `flavor-profile(ingredient list + cooking techniques)`
**Contract:** reduce(ingredients, extract_flavor_contribution) accumulating into a profile → flavor profile with dominant notes, supporting notes, gaps, and potential conflicts.
**Composes:** reduce, map, substitute. **Antidote:** season.
---

## COOKING PATTERN: ratio [cooking, constant]
**Invoke:** `ratio(dish type + target quantity)`
**Contract:** constant(ratio_for_dish_type); scale the invariant ratio to target quantity → precise quantities derived from ratio + scale; ratio does not change with scale.
**Composes:** constant, scale, guard. **Antidote:** recipe.
---

## COOKING PATTERN: technique [cooking, apply]
**Invoke:** `technique(ingredients + desired transformation + available equipment)`
**Contract:** apply(cooking_method, to=ingredients); verify prerequisites; use sensory cues for endpoint → transformed ingredient with specified properties OR Err(technique prerequisites not met).
**Composes:** apply, guard, result. **Antidote:** substitute.
---

## COOKING PATTERN: menu [cooking, compose]
**Invoke:** `menu(occasion + constraints + target experience)`
**Contract:** compose(starter, main, side, dessert); check no profile/texture duplication; verify narrative arc → balanced menu with logical progression and feasible execution, OR the blocking constraint.
**Composes:** compose, timing, flavor-profile. **Antidote:** recipe.
---
