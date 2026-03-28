# How to Write a Landing Page

> Solved with `pipe(hook, desire, problem-agitate-solve, proof, cta, objection, guarantee)`

A SaaS founder has built a project management tool and needs a landing page that converts cold traffic from paid ads into free trial signups. The product is good. The page currently converts at 1.2%.

---

## Step 1: hook — Stop the right reader

Before a word of body copy is written, the page needs a hook that works in the first three seconds. The hook's job is not to explain the product; it is to make the target reader stop and feel: "this is for me."

Research the reader first. The target reader is a team lead managing 5–15 people who is losing time to status meetings and scattered Slack threads. The hook names that exact situation.

```
hook(reader_situation, primary_position)
→ "Your team is busy. Your projects are still late."
```

The hook works because it names a specific, recognized frustration. It does not describe the product. It does not say "introducing." It does not explain anything. It stops the reader with their own reality.

---

## Step 2: desire — Surface what they already want

With the hook creating attention, the next move is to name the desire that the problem implies — not the desire for a tool, but the desire for the outcome the tool enables.

```
desire(reader_context)
→ "What you want is simple: know exactly where every project stands,
   without the 9am standups."
```

The desire is already in the reader. The copy doesn't create it — it names it. The reader who reads this feels recognized, not pitched. That recognition is the beginning of trust.

---

## Step 3: problem-agitate-solve — Build the case for change

Now deploy the PAS structure. The problem has been named; the agitate phase expands what staying in the problem actually costs; the solve introduces the product as the specific relief.

```
problem_agitate_solve(
  problem: "Status meetings eat 6 hours a week. Slack threads lose critical decisions.
            Projects slip not because people aren't working — but because no one can see
            the whole picture at once.",
  agitate: "That's 300 hours a year in status theater. That's decisions made in DMs
            that nobody can find six weeks later. That's a team that's working hard
            and still delivering late — because the system is missing, not the effort.",
  solve: "ProjectPulse gives every project a single source of truth.
          Status visible. Blockers surfaced. Decisions recorded.
          Your team stays in flow. You stay informed. Projects ship."
)
```

The agitate is not exaggerated — it is specific. 300 hours is a calculable number for anyone running a 5-person team. Calculated pain is more persuasive than described pain.

---

## Step 4: proof — Make the claim credible

The solve section made a promise. Proof converts that promise from assertion to belief. The most powerful proof for this reader is social proof from people in their situation — not general testimonials, but specific outcomes from recognizable team types.

```
proof(
  type: social_proof,
  source: "Alex M., Engineering Lead at Fathom — 8-person team",
  claim: "We cut our weekly status meeting from 60 minutes to zero.
         Everything the meeting used to cover is visible in ProjectPulse
         before 9am. Three months in, we've shipped two features that
         were previously stuck for six weeks."
)
```

The proof is specific on every dimension: who (named, titled, team size), what changed (specific meeting abolished), and the outcome (specific features shipped). Vague proof — "great tool, highly recommend" — provides no conversion value.

---

## Step 5: cta — Direct the ready reader

By this point, the reader has been hooked, their desire has been named, their problem has been agitated and solved, and their skepticism has been addressed with proof. The ready reader needs to be directed to exactly one action.

```
cta(
  action: "start_free_trial",
  language: "Start your free 14-day trial — no credit card required",
  friction_note: "Takes 3 minutes to set up your first project"
)
```

The CTA is action-verbbed ("Start"), addresses financial friction ("no credit card"), and addresses effort friction ("3 minutes"). It does not offer "Learn More" or "See Plans" — it directs to the single most valuable action.

---

## Step 6: objection — Address what holds them back

At the CTA, the reader who wants to act but hasn't yet has an objection holding them back. The most common objections for a new tool: "this will take forever to set up" and "my team won't actually use it." Name them and resolve them before they terminate the conversion.

```
objection(
  name: "Setup is a project in itself",
  validate: "Fair — most tools promise simple setup and deliver a week of migration work.",
  resolve: "ProjectPulse imports from Asana, Trello, or CSV in one click.
           Your first project is running in 3 minutes, not 3 days."
)

objection(
  name: "My team won't switch tools",
  validate: "Every team lead's real fear. A tool your team ignores is worse than no tool.",
  resolve: "ProjectPulse works where your team already works — Slack, GitHub, Google Docs.
           They don't change their workflow. They just stop losing track of it."
)
```

---

## Step 7: guarantee — Remove the last barrier

The final friction at the conversion moment is financial risk. The guarantee eliminates it by transferring the risk to the seller.

```
guarantee(
  terms: "30-day money-back guarantee, no questions asked",
  framing: "If ProjectPulse doesn't save your team at least one meeting per week
            in your first 30 days, we'll refund every dollar. No forms. No arguing.
            Just email one word: refund.",
  placement: "immediately above the final CTA"
)
```

The guarantee is specific (30 days), bold (one word: "refund"), and directly connected to the promise (saves meetings). A buried, conditional guarantee is no guarantee. This one stands front and center.

---

## Key Insight

The landing page is not a brochure. It is an argument. The hook opens the argument by naming the reader's reality. The desire surfaces what they already want. PAS builds the case that the status quo is costly and the offer is the relief. Proof converts that case from assertion to belief. The CTA collects that belief into action. Objections clear the path when readers hesitate. The guarantee removes the last risk.

Every element has a function. Remove any one of them and the argument breaks at that point. A 1.2% conversion rate is almost always a structural problem before it is a language problem: the argument is incomplete, not merely poorly written.
