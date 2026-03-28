# How to Rewrite Weak Copy

> Solved with `pipe(reader, cut, specificity, voice, contrast, rewrite)`

A health coaching app has a homepage hero section that isn't converting. The current copy reads: "Transform your health journey with personalized coaching and evidence-based strategies for lasting wellness." The founder knows it's weak but doesn't know why or how to fix it.

---

## Step 1: reader — Diagnose before you rewrite

The first mistake of copy rewrites is beginning with the words. Begin with the reader. Before changing a single word, understand who the copy is for and what they actually need to hear.

The reader: a 35-45 year old professional who has tried diets and exercise plans before, had some success, and lost it. They are skeptical of promises. They don't believe in "transformation" anymore — they've heard it too many times. They are tired. They want to actually change, not to try another thing.

```
reader(
  specific: "35-45 year old professional, prior attempts, skepticism about transformation claims"
)
→ diagnosis: the current copy speaks to the wrong reader (aspirational beginner)
              using the wrong language (transformation, wellness journey)
              and creates no felt recognition for the actual target reader
```

The rewrite cannot begin without this diagnosis. Without knowing who the reader is, every change is a guess.

---

## Step 2: cut — Remove everything that doesn't earn its place

Read the original copy through the conversion lens: "Transform your health journey with personalized coaching and evidence-based strategies for lasting wellness."

Apply the filter: does each element increase conversion probability with the actual reader?

```
cut(
  predicate: increases_conversion_probability,
  apply_to: each_word
)

"Transform" → cut (the skeptical reader has heard this word; it triggers defense, not desire)
"your health journey" → cut ("journey" is wellness marketing cliché; the reader rolls their eyes)
"personalized coaching" → keep provisionally (this is a genuine differentiator)
"evidence-based strategies" → cut (vague; what evidence? which strategies? sounds like a brochure)
"lasting wellness" → cut ("wellness" is a word the target reader has learned to distrust)
```

What remains after cutting: "personalized coaching." This is the kernel. Everything else was noise or cliché.

---

## Step 3: specificity — Replace vague with precise

"Personalized coaching" is kept provisionally — but it is still abstract. The rewrite must make it specific: specific about who, specific about what changes, specific about the result.

```
specificity(
  input: "personalized coaching",
  questions: [
    "What specifically does the coaching do?",
    "What specific result does it produce?",
    "In what specific timeframe?"
  ]
)
→ "A coach who knows your history reviews your week every Monday.
   Not a plan. An actual human who sees why last Tuesday failed
   and adjusts Wednesday."
```

The specificity here is: specific cadence (every Monday), specific mechanism (reviews your week), specific differentiator (actual human vs. plan/algorithm), and a specific scenario (last Tuesday failed, adjusts Wednesday). This is not a description of coaching features — it is a specific experience the reader can imagine themselves in.

---

## Step 4: voice — Calibrate to the reader, not to "wellness brand"

The original copy was written in "wellness brand voice": aspirational, polished, clinical in its claim-making. The actual reader has been exposed to this voice for years and is resistant to it. The voice for this reader needs to be direct, a little wry, and honest about the fact that previous attempts didn't stick.

```
voice(
  calibrate_to: "skeptical-but-hopeful professional who has tried before",
  register: "direct, honest, slightly self-aware about the clichés",
  not: "aspirational wellness marketing"
)
→ tone shift: away from "transform your journey" toward "actually make it stick"
```

Voice adjustment is not just about individual words — it is about the stance the copy takes toward the reader. The new copy's stance is: "We know you've heard transformation promises before. This is different because..."

---

## Step 5: contrast — Make the alternative visible

The rewritten copy gains power by contrasting itself against the failed approaches the reader has already tried. This contrast does two things: it demonstrates empathy (the copy knows about the previous attempts), and it makes the offer's differentiation clear.

```
contrast(
  before: "another 12-week plan that works until life happens",
  after: "a coach who adjusts when life happens"
)
→ "Most health apps give you a plan that falls apart the first week
   you're traveling. We give you a coach who adjusts the plan
   when you're traveling."
```

The contrast is specific about the failure mode (first week you're traveling), which is a real, recognized experience for this reader. It makes both sides vivid and makes the differentiation self-evident.

---

## Step 6: rewrite — Produce the improved version

Combine the diagnosis, the surviving elements, the specificity, the calibrated voice, and the contrast into the rewritten copy.

```
rewrite(
  kernel: "personalized coaching",
  diagnosis: "skeptical professional, prior failed attempts",
  specificity: "coach who reviews your week every Monday and adjusts",
  voice: "direct, honest, anti-cliché",
  contrast: "plan that fails vs. coach who adjusts when life happens"
)
→ Hero headline: "Finally. A health coach who adjusts when life happens."
→ Subhead: "Your coach reviews your week every Monday and tells you what to do next —
            not what the original plan said, but what actually makes sense now."
→ CTA: "Meet your coach — it's free for 14 days"
```

The original: 14 words of cliché that the reader's skepticism filters before processing.
The rewrite: a headline that names their exact history ("finally"), addresses their exact fear (plans that fail when life happens), and promises a specific mechanism (reviews weekly, adjusts in real time).

---

## Key Insight

The original copy failed at Step 1: the reader diagnosis. It was written for the aspirational wellness market, not for the skeptical professional who has already failed at several of those products. Every rewrite should begin with reader diagnosis before touching words — because the words are symptoms of a deeper problem: the copy is aimed at the wrong reader or speaks to the wrong desire.

The rewrite process is: understand who you're for → cut what doesn't serve them → be specific about what you actually offer → match the voice they trust → contrast with what they've already tried → produce the specific version that lands for this specific person.
