// Package validator provides composable validation chains that collect errors
// or short-circuit on the first failure.
package validator

// ValidationResult[T] holds the outcome of a validation.
type ValidationResult[T any] struct {
	ok     bool
	value  T
	errors []string
}

// IsOk returns true if the validation passed.
func (r ValidationResult[T]) IsOk() bool { return r.ok }

// IsErr returns true if the validation failed.
func (r ValidationResult[T]) IsErr() bool { return !r.ok }

// GetValue returns the validated value (meaningful only when IsOk).
func (r ValidationResult[T]) GetValue() T { return r.value }

// GetErrors returns all error messages.
func (r ValidationResult[T]) GetErrors() []string { return r.errors }

// GetOrElse returns the value if Ok, or def if Err.
func (r ValidationResult[T]) GetOrElse(def T) T {
	if r.ok {
		return r.value
	}
	return def
}

// Rule is a single validation rule: a predicate and a message generator.
type Rule[T any] struct {
	Check   func(T) bool
	Message func(T) string
}

// NewRule creates a Rule with a static error message.
func NewRule[T any](check func(T) bool, msg string) Rule[T] {
	return Rule[T]{
		Check:   check,
		Message: func(T) string { return msg },
	}
}

// NewRuleDynamic creates a Rule with a dynamic error message.
func NewRuleDynamic[T any](check func(T) bool, msgFn func(T) string) Rule[T] {
	return Rule[T]{Check: check, Message: msgFn}
}

// Validator[T] is a composable validator that collects all errors by default.
//
// Rules proved in Lean (validator section of proofs/lean/Uncode/Level2.lean), about a model:
// collect-all passes exactly when every rule passes; its messages are those of the failing
// rules, in order, none invented and none dropped; stopping at the first failure gives the
// first of those messages; the two modes never disagree on pass or fail; And and Or can be
// bracketed either way; when both sides of an Or fail, the messages of both are kept.
// This code is tested against those rules, not proved.
type Validator[T any] struct {
	// Each part gives the messages for what is wrong, or none. A rule is a part that gives
	// at most one message; an Or is a part that may give several.
	parts []func(T) []string
}

// New creates a Validator from the given rules.
func New[T any](rules ...Rule[T]) *Validator[T] {
	parts := make([]func(T) []string, len(rules))
	for i, r := range rules {
		r := r
		parts[i] = func(value T) []string {
			if r.Check(value) {
				return nil
			}
			return []string{r.Message(value)}
		}
	}
	return &Validator[T]{parts: parts}
}

// Validate runs every rule against value and collects every error (no short-circuit).
func (v *Validator[T]) Validate(value T) ValidationResult[T] {
	var errs []string
	for _, part := range v.parts {
		errs = append(errs, part(value)...)
	}
	if len(errs) > 0 {
		return ValidationResult[T]{errors: errs}
	}
	return ValidationResult[T]{ok: true, value: value}
}

// Call is an alias for Validate, allowing the validator to be used as a function.
func (v *Validator[T]) Call(value T) ValidationResult[T] {
	return v.Validate(value)
}

// ValidateShortCircuit stops at the first part that fails and gives its messages.
func (v *Validator[T]) ValidateShortCircuit(value T) ValidationResult[T] {
	for _, part := range v.parts {
		if errs := part(value); len(errs) > 0 {
			return ValidationResult[T]{errors: errs}
		}
	}
	return ValidationResult[T]{ok: true, value: value}
}

// And combines two validators: all rules from both must pass.
func (v *Validator[T]) And(other *Validator[T]) *Validator[T] {
	combined := make([]func(T) []string, 0, len(v.parts)+len(other.parts))
	combined = append(combined, v.parts...)
	combined = append(combined, other.parts...)
	return &Validator[T]{parts: combined}
}

// Or creates a validator that passes if either validator passes. The second is tried only
// if the first fails. If both fail, the messages of both are kept, the first side's first.
// Until 24 Nov 2026 both lists were replaced by the fixed text "neither validator passed".
func (v *Validator[T]) Or(other *Validator[T]) *Validator[T] {
	return &Validator[T]{parts: []func(T) []string{func(value T) []string {
		first := v.Validate(value)
		if first.ok {
			return nil
		}
		second := other.Validate(value)
		if second.ok {
			return nil
		}
		return append(append([]string{}, first.errors...), second.errors...)
	}}}
}

// Validate applies multiple validators with short-circuit on first failure.
func Validate[T any](value T, validators ...*Validator[T]) ValidationResult[T] {
	for _, v := range validators {
		r := v.Validate(value)
		if !r.ok {
			return r
		}
	}
	return ValidationResult[T]{ok: true, value: value}
}

// ValidateAll collects all errors from all validators.
func ValidateAll[T any](value T, validators ...*Validator[T]) ValidationResult[T] {
	var all []string
	for _, v := range validators {
		r := v.Validate(value)
		if !r.ok {
			all = append(all, r.errors...)
		}
	}
	if len(all) > 0 {
		return ValidationResult[T]{errors: all}
	}
	return ValidationResult[T]{ok: true, value: value}
}
