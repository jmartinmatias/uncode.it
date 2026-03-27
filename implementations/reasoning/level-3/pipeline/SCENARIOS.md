# Pipeline — Scenarios

Behavioral scenarios that any implementation of pipeline must satisfy.

---

## S1: Data flows through stages in defined order
Input/Given: A pipeline with stages [A, B, C] and an input value.
Expected: A receives the input; B receives A's output; C receives B's output.
Must NOT: Execute stages out of order; skip any stage.

---

## S2: Each stage receives the output of the previous stage
Input/Given: Stage A transforms input X to Y; stage B is next.
Expected: B is called with Y, not X.
Must NOT: Pass the original input to every stage; pass an intermediate value other than the direct predecessor's output.

---

## S3: Stage failure stops the pipeline and returns Err
Input/Given: Stage B returns Err; stages C and D are registered after B.
Expected: Pipeline returns Err at the point of B's failure; C and D are never called.
Must NOT: Continue executing stages after a failure; return Ok when a stage failed.

---

## S4: All stages complete successfully → final stage output returned
Input/Given: A pipeline where every stage returns Ok(value).
Expected: The pipeline returns Ok(value) where value is the output of the last stage.
Must NOT: Return an intermediate stage's output; wrap the result in an additional layer.

---

## S5: Empty pipeline ≡ identity — input passes through unchanged
Input/Given: A pipeline with no stages; any input value.
Expected: The pipeline returns Ok(input) — the input unchanged.
Must NOT: Return None/undefined; error on an empty pipeline.
