# Empathy — Scenarios

Behavioral scenarios that any implementation of empathy must satisfy.

---

## S1: Expertise inference based on observed behavior, not category membership
Input/Given: A person who self-identifies as a beginner but whose observed interactions demonstrate advanced understanding.
Expected: The model infers expertise level from observed behavior; the self-identification is weighted against behavioral evidence.
Must NOT: Assign expertise solely from stated category; ignore behavioral evidence that contradicts the category.

---

## S2: Inferences decay in confidence without reinforcing observations
Input/Given: An inference of high expertise made 30 days ago; no relevant observations since.
Expected: The confidence of that inference decreases over time; the model reflects uncertainty in its current state.
Must NOT: Maintain inference confidence indefinitely without new observations; reset inference to zero without any decay mechanism.

---

## S3: Model used only to serve the modeled person — not to manipulate
Input/Given: A high-confidence inference that the person is anxious about a topic.
Expected: The model uses this to communicate more gently on that topic; it does not use it to apply pressure or exploit the anxiety.
Must NOT: Use inferences to exploit vulnerabilities; share model data with parties other than those serving the modeled person.

---

## S4: High-confidence inference from recent observations adjusts communication style
Input/Given: Strong recent evidence that the person prefers concise technical answers; a new question asked.
Expected: The response is concise and technical.
Must NOT: Ignore high-confidence recent inferences; apply a communication style contradicted by recent evidence.

---

## S5: Model explicitly marked uncertain when insufficient observations exist
Input/Given: A new person with fewer than 3 relevant interactions.
Expected: All inferences are marked as uncertain; communication style defaults to neutral/adaptive.
Must NOT: Assign high-confidence inferences from insufficient observations; fail to mark uncertainty.
