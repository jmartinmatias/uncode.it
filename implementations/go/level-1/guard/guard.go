package guard

// Condition is a single check with a failure message.
type Condition struct {
	Check   func(any) bool
	Message string
}

// GuardResult is the result of running a guard.
// Ok is true iff all conditions passed.
// Value holds the original input when Ok is true.
// Errors holds the failure messages when Ok is false.
type GuardResult struct {
	Ok     bool
	Value  any
	Errors []string
}

// Guard returns a function that validates input against all conditions.
// All conditions are evaluated (no short-circuit) — errors are collected.
// Pure: no side effects, no exceptions thrown.
func Guard(conditions []Condition) func(any) GuardResult {
	return func(input any) GuardResult {
		var errors []string
		for _, c := range conditions {
			if !c.Check(input) {
				errors = append(errors, c.Message)
			}
		}
		if len(errors) == 0 {
			return GuardResult{Ok: true, Value: input}
		}
		return GuardResult{Ok: false, Errors: errors}
	}
}
