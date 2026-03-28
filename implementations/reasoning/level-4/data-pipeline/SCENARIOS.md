# Data-Pipeline — Scenarios

Behavioral scenarios that any implementation of data-pipeline must satisfy.

---

## S1: Data flows through ingestion → transformation → output stages
Input/Given: A pipeline with ingestion, transformation, and output stages; valid input data.
Expected: Data passes through all three stages in order; output stage receives transformed data.
Must NOT: Skip any stage; reverse the stage order; pass raw input directly to the output stage.

---

## S2: Transformation failure → pipeline fails with Err at that stage
Input/Given: A transformation stage that encounters invalid data and returns Err.
Expected: The pipeline returns Err identifying the transformation stage; the output stage is not executed.
Must NOT: Write partial output; continue to the output stage after transformation failure.

---

## S3: Output is written only after all transformations succeed
Input/Given: A multi-step transformation where the final step fails.
Expected: No output is written; the pipeline returns Err.
Must NOT: Write partial output before all transformations complete; write output and then return Err.

---

## S4: Pipeline is restartable — failed pipeline can be re-run from last checkpoint
Input/Given: A pipeline that failed at the transformation stage; a checkpoint was saved after ingestion.
Expected: Re-running the pipeline resumes from the post-ingestion checkpoint; ingestion is not repeated.
Must NOT: Require a full restart from the beginning when a checkpoint exists; corrupt the checkpoint on failure.

---

## S5: Schema validation at ingestion — malformed input is rejected before transformation
Input/Given: Input data that does not conform to the declared schema (missing required field, wrong type).
Expected: The pipeline returns Err("schema_validation_failed") at ingestion; transformation and output stages are never called.
Must NOT: Pass malformed data to the transformation stage; silently coerce invalid input.
