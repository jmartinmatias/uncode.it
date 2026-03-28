# unplan.it Epistemology

How we know things in planning. The sources of evidence, their reliability, and the standards of proof.

Planning is an epistemic discipline: the planner forms beliefs about what actions will produce what outcomes and commits resources accordingly. Every plan is a bet on a set of beliefs about an uncertain future. The quality of the planning process matters more than the accuracy of any single plan — but only execution outcomes verify that the process actually works.

---

## The Falsification Criterion

**Execution outcomes versus plan are the only test.**

A plan that was never updated and was never wrong is not a sign of good planning — it is a sign of sandbagging or luck. Good planning is revealed by two simultaneous conditions: outcomes are achieved, AND the plan was revised honestly when conditions changed.

A planning process that consistently produces accurate initial estimates is a sign of sandbagging. A planning process that never misses its estimates but also never achieves its goals is optimizing for the wrong criterion. The test is: do plans guide execution to successful outcomes, and do the plans update when reality differs from expectations?

This rules out most of what passes for planning wisdom in practice:
- Plans that were "right" because the scope was reduced to fit the timeline
- Plans that were "accurate" because every assumption held (and assumptions were never tested)
- Plans that "succeeded" because the success criteria were revised downward after execution
- Teams that "hit their commitments" by padding every estimate to ensure under-promise over-deliver

---

## Five Evidence Sources

### 1. Historical Evidence

The primary calibration source. Velocity data from past sprints, project completion rates, estimate-to-actual ratios, failure modes that recur.

Historical data tells you how long things actually take, how often risks materialize, and where your estimates are systematically wrong. A team that tracks its estimate-to-actual ratio over 20 sprints has empirical evidence about its planning bias. A project manager who records which categories of work chronically slip has data for improving future estimates.

**Reliability:** High for calibrating systematic biases; moderate for predicting novel work; low for transfer to new domains, teams, or technologies.

**Failure modes:** Survivorship bias (only completed projects are in the record; failed projects that were stopped may have different properties); regime change blindness (past data may not predict future performance if team, technology, or market has changed materially); sample size insufficiency (too few data points for statistical validity).

**Key operations:** `estimate`, `data-driven-planning`, `monte-carlo-simulation`

### 2. Analytical Decomposition

Breaking complex goals into components to understand what they require. Work breakdown structure, dependency analysis, critical path identification, capacity modeling.

Analysis turns "can we do this?" from a feeling into a calculation. Decomposing a project into tasks and estimating each component produces a bottom-up schedule that can be compared against the desired date. If the sum of estimates exceeds the available time, the analysis has revealed a planning problem before resources are committed.

**Reliability:** High for identifying structural constraints (dependencies, minimum times, resource requirements); moderate for estimating novel work even after decomposition; low for predicting emergent outcomes in complex systems.

**Failure modes:** Decomposition incompleteness (missing hidden work); estimate-at-decomposition-level error (leaf nodes have significant uncertainty); missing integration overhead (tasks estimate correctly, coordination and rework are not captured).

**Key operations:** `decompose`, `work-breakdown-structure`, `critical-path-method`, `estimate`

### 3. Expert Judgment

Experienced estimators, domain experts, and the people doing the work. Irreplaceable for novel work where no historical data exists.

Expert judgment is the only evidence source for work that has never been done before. A team deploying a technology for the first time has no historical data; their estimate is expert judgment about how hard the technology is and how fast they learn. Expert judgment is also the primary source for identifying risks and assumptions — experts know where the hidden landmines are.

**Reliability:** High for directional assessment and risk identification; moderate for precise duration estimates; subject to anchoring, overconfidence, and availability bias.

**Failure modes:** Overconfidence (experts know more than novices but still underestimate their uncertainty); anchoring (early estimates anchor subsequent ones, even when they are wrong); Dunning-Kruger at the boundary of expertise (experts extrapolate confidently beyond their domain knowledge).

**Key operations:** `estimate`, `pre-mortem`, `assumption-surfacing`

### 4. Participatory Evidence

The people who will execute the work know the most about what it requires. Their input is primary data; ignoring it introduces systematic error.

Participation is not just a motivational strategy — it is an epistemic strategy. The person who will write the code knows things about the technical constraints that the project manager does not. The person who will do the customer outreach knows which segments are receptive. Participatory planning accesses this distributed knowledge. Planning without participation guesses at things that could be known.

**Reliability:** High for work within the participant's domain; subject to the same biases as expert judgment; social dynamics (groupthink, status deference) can distort group participatory estimates.

**Failure modes:** Social pressure (the team estimates what it thinks leadership wants to hear); groupthink (the first estimate anchors the group); representation bias (only the most vocal participate; silent members with important knowledge do not contribute).

**Key operations:** `estimate` (participatory forms), `pre-mortem`, `assumption-surfacing`, `participatory-planning`

### 5. Empirical Execution

The only source that cannot be biased in the conventional sense: what actually happened when the plan was executed. Velocity from completed sprints, actual project durations, outcomes from executed strategies.

Empirical execution is the test. All other evidence sources are predictions about what will happen; empirical execution is what did happen. The discipline of tracking execution carefully and comparing it honestly against plan — without rationalizing deviations or revising history — is what converts planning from an art form into a learning system.

**Reliability:** The most reliable source for past behavior; relevance to future predictions depends on stability of conditions.

**Failure modes:** Memory revision (teams remember their successes and forget their failures; actual performance looks better than it was); outcome attribution error (confusing lucky outcomes with good planning; confusing bad luck with bad planning); environment change blindness (past performance may not predict future performance in changed conditions).

**Key operations:** `monitor`, `revise`, `data-driven-planning`

---

## The Knowledge Hierarchy

```
L9 Philosophy     — Why: the purpose and ethics of planning
L8 Evolution      — What changed: how planning practices and constraints shift over time
L7 Frameworks     — Why it works: theoretical models of planning, systems, and decisions
L6 Systems        — How sustained: repeatable organizational processes for ongoing planning
L5 Plan Types     — How for what: complete plan forms optimized for specific purposes
L4 Patterns       — How in practice: recognizable multi-step planning workflows
L3 Techniques     — How precisely: methods with defined inputs and outputs
L2 Structures     — What results: the stable forms that emerge from planning operations
L1 Operations     — What you do: the actions planners take on goals, resources, and plans
L0 Atoms          — What exists: the irreducible concepts of the planning domain
```

Each level is only as reliable as the level below it. A sophisticated scenario analysis built on poorly-defined goals is worse than no scenario analysis — it provides false confidence in the wrong directions. A Monte Carlo simulation built on biased estimates produces confident probability distributions for the wrong outcomes.

---

## Epistemic Practices for Planners

**1. Write the plan before committing.** Unexpressed plans cannot be falsified. The written plan is the pre-commitment that prevents post-hoc rationalization. If you do not write down what you expected to happen, you will remember having expected whatever actually happened.

**2. Track estimates versus actuals.** Most planners remember their accurate predictions and forget their inaccurate ones. Systematic tracking reveals the true picture. A team that discovers it consistently takes 1.8x its estimate to complete work can apply that calibration factor to improve future estimates.

**3. Distinguish between "the plan is intact" and "the execution is going well."** Execution that is on schedule against a plan with violated assumptions is not a success. The question is not "are we on track?" but "are our assumptions still valid?" If an assumption has been violated but we are still on schedule, the plan needs revision even if the date looks achievable.

**4. Surface assumptions before committing.** Plans built on implicit assumptions fail when those assumptions are violated without anyone knowing they were assumptions. Making assumptions explicit does not prevent them from being wrong — but it makes violations detectable.

**5. Separate the plan from the planner.** Organizational cultures that punish plan revision suppress the honest updating of beliefs in response to evidence. The epistemic health of planning depends on the ability to say "we were wrong, here is what we learned, here is the updated plan" without social cost.

---

## Epistemic Humility as Practice

The most dangerous planner is one who has been right many times and has concluded that they are good at predicting. Luck and skill are not distinguishable from inside a small sample size. The epistemically humble planner:

- Holds plans with confidence proportional to the quality of evidence behind them
- Distinguishes between "the plan is working" and "the conditions that made the plan work are holding"
- Updates probabilities when evidence contradicts expectations rather than explaining away the evidence
- Builds plans with explicit mechanisms for detecting and responding to being wrong

The planning process that produces the best outcomes is not the one that produces the most accurate initial plans. It is the one that produces plans that are good enough to start execution, detects deviation fastest, and corrects most effectively. Adaptability over accuracy. Speed of learning over precision of initial prediction.
