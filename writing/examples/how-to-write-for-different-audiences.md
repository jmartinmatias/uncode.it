# How to Write for Different Audiences

> Solved with `pipe(reader, segmentation, voice, tone, empathy, personalization)`

A financial planning software company has one product but three distinct audiences: freelancers managing irregular income, small business owners tracking multiple revenue streams, and CFOs at 50-100 person companies. Their current marketing speaks to everyone generically and converts nobody well.

---

## Step 1: reader — Build a distinct model for each audience

The first step is to resist the temptation to find a message that works for all three. It doesn't exist. Each audience has different problems, different language, different trust thresholds, and different reasons for action. Build a separate reader model for each.

```
reader(audience: "freelancer")
→ problem: income arrives in lumps; can't tell if they're having a good year or a good month
→ language: "feast or famine", "I don't know what to pay myself", "tax season panic"
→ trust: skeptical of complex software; has tried spreadsheets; fear of over-investing in a tool
→ desire: feel in control of money without becoming an accountant

reader(audience: "small_business_owner")
→ problem: multiple revenue sources; hard to know which services are profitable
→ language: "I'm working harder but I'm not sure I'm making more", "cash flow"
→ trust: has been burned by software that requires a consultant to set up
→ desire: clarity on what's actually working without hiring a bookkeeper

reader(audience: "cfo")
→ problem: needs audit-ready reporting; current tools require too much manual reconciliation
→ language: "reconciliation", "GAAP compliance", "close process", "stakeholder reporting"
→ trust: high skepticism; will verify claims; needs vendor credibility signals
→ desire: reduce close time and eliminate reconciliation errors
```

Three different problems. Three different languages. Three different trust profiles. The same product solves all three — but the copy that serves each must be built from each reader's model, not from the product's feature list.

---

## Step 2: segmentation — Create distinct copy paths, not one path

Segmentation is the system decision: each reader type gets a distinct copy path. This is not three different products — it is three different doors into the same product, each speaking directly to one reader's specific situation.

```
segmentation(
  dimensions: ["primary_use_case", "company_size", "role"],
  segments: [
    {label: "freelancer", door: "/for-freelancers"},
    {label: "small_business", door: "/for-small-business"},
    {label: "cfo", door: "/for-finance-teams"}
  ]
)
→ homepage routes each reader type to their own landing page
→ email acquisition paths are segment-specific from the first opt-in
→ no copy must serve all three simultaneously
```

The failure mode of single-path marketing: you write for the broadest commonality, which means you write something specific to nobody. Segmentation eliminates this failure by allowing each path to be fully specific.

---

## Step 3: voice — Calibrate per segment, within brand constraints

The brand has one voice. But voice can be expressed differently for each segment while remaining coherent. The freelancer path is more conversational and acknowledges the informal nature of freelance finances. The CFO path is more precise, uses industry language correctly, and signals institutional credibility.

```
voice(
  brand_voice: "clear, direct, non-condescending about money",

  freelancer_calibration: "peer-to-peer, acknowledges chaos, wry about the tax season panic",
  small_business_calibration: "owner-to-owner, acknowledges real tradeoffs, practical",
  cfo_calibration: "professional, domain-fluent, evidence-based, no simplification"
)

→ freelancer: "Know exactly what to pay yourself — even when this month looks nothing like last month."
→ small_business: "See which of your services are actually profitable. It's usually not the ones you think."
→ cfo: "Automated reconciliation and audit-ready reports. Close in 3 days, not 10."
```

The same brand. Three calibrations. Each speaks exactly the right language for its reader.

---

## Step 4: tone — Match the emotional register of each segment

Beyond voice, tone must match each segment's emotional state when they arrive at the copy. The freelancer is anxious and a little overwhelmed. The small business owner is stressed but practical. The CFO is analytical and evaluating.

```
tone(
  freelancer: "reassuring + honest about the chaos; not condescending",
  small_business: "grounded + practical; respects that they've seen sales pitches",
  cfo: "precise + evidence-led; no enthusiasm, just accurate claims"
)
```

Tonal mismatch is one of the most common audience-writing failures. Using the CFO's analytical tone for the anxious freelancer makes them feel like they're looking at a software tool, not a solution. Using the freelancer's reassuring tone for the CFO signals that the vendor doesn't understand their world.

---

## Step 5: empathy — Name each segment's specific experience

Empathy in each segment path must be specific to that segment's actual experience — not "we understand managing money is hard" but the specific difficulty each reader lives with.

```
empathy(
  freelancer: "You hit $8k in May and $1,200 in June. The spreadsheet says you're fine.
              You don't feel fine. You're not sure if you can afford to say yes to this project
              or if you need to hustle for another one."
)

empathy(
  small_business: "You're billing more than you were three years ago. You're not sure
                  you're taking home more. Your bookkeeper tells you one thing.
                  The bank balance tells you another."
)

empathy(
  cfo: "Your close process takes 10 days because three systems don't talk to each other
       and two people spend Monday through Wednesday manually reconciling the gap.
       You've presented the problem to leadership twice. The answer was 'make it work.'"
)
```

Each empathy statement is specific to the reader's actual experience. The freelancer recognizes May and June; the small business owner recognizes the billing-vs-income confusion; the CFO recognizes the 10-day close and the "make it work" response from leadership. Recognition is the product of research, not of warmth.

---

## Step 6: personalization — Use behavioral signals to refine within segments

After segments are established and copy is calibrated per segment, use behavioral signals to personalize further within each segment path. The freelancer who has viewed the pricing page three times gets different copy than the one who has only read the blog.

```
personalization(
  segment: "freelancer",
  signal: "viewed_pricing_page_3x_without_trial_signup",
  hypothesis: "price or setup complexity is the friction holding them back"
)
→ trigger email: "Setting up takes 8 minutes. Here's a video of a freelance designer
                 doing it start to first report."
→ the friction is named and addressed; the reader who was held back by setup fear now has evidence

personalization(
  segment: "cfo",
  signal: "downloaded_security_documentation",
  hypothesis: "evaluating for enterprise compliance; security is the current decision gate"
)
→ trigger: send case study from similar-size company that passed SOC 2 audit using the platform
→ the behavioral signal reveals where in the evaluation they are; personalization serves that position
```

---

## Key Insight

Writing for different audiences is not writing different things about the same product. It is understanding that the product doesn't speak — the copy does, and the copy speaks to specific people. The same product can be described as a lifeline for a panicking freelancer, a clarity tool for a pragmatic business owner, and a system efficiency driver for a CFO — and all three descriptions can be simultaneously true.

The discipline: build each reader model from research before touching copy. Segment before writing. Calibrate voice per segment within brand constraints. Match tone to emotional state. Make empathy specific. Then use behavioral signals to refine further within each segment. The result is copy that makes each reader feel the product was built for them — because for the purposes of each path, it was.
