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
	// change is applied to the value after every part has passed. nil means no change.
	change func(T) T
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
	return ValidationResult[T]{ok: true, value: v.changed(value)}
}

// changed applies the validator's change, if it has one.
func (v *Validator[T]) changed(value T) T {
	if v.change == nil {
		return value
	}
	return v.change(value)
}

// Map gives a validator that changes the value after it has passed. A failure passes through
// and fn is not called. The rules themselves always see the value as it was given.
func (v *Validator[T]) Map(fn func(T) T) *Validator[T] {
	return &Validator[T]{parts: v.parts, change: func(value T) T { return fn(v.changed(value)) }}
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
	return ValidationResult[T]{ok: true, value: v.changed(value)}
}

// And combines two validators: all rules from both must pass.
func (v *Validator[T]) And(other *Validator[T]) *Validator[T] {
	combined := make([]func(T) []string, 0, len(v.parts)+len(other.parts))
	combined = append(combined, v.parts...)
	combined = append(combined, other.parts...)
	and := &Validator[T]{parts: combined}
	if v.change != nil || other.change != nil {
		and.change = func(value T) T { return other.changed(v.changed(value)) }
	}
	return and
}

// Or creates a validator that passes if either validator passes. The second is tried only
// if the first fails. If both fail, the messages of both are kept, the first side's first.
// Until 24 Nov 2026 both lists were replaced by the fixed text "neither validator passed".
func (v *Validator[T]) Or(other *Validator[T]) *Validator[T] {
	or := v.orParts(other)
	if v.change == nil && other.change == nil {
		or.change = nil // nothing to change, so no side is run a second time to find out which passed
	}
	return or
}

func (v *Validator[T]) orParts(other *Validator[T]) *Validator[T] {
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
	}}, change: func(value T) T {
		// The change of whichever side passed, the first side first.
		if v.Validate(value).ok {
			return v.changed(value)
		}
		return other.changed(value)
	}}
}

// Validate applies multiple validators with short-circuit on first failure.
func Validate[T any](value T, validators ...*Validator[T]) ValidationResult[T] {
	for _, v := range validators {
		r := v.Validate(value)
		if !r.ok {
			return r
		}
		value = r.value // each validator sees what the one before gave back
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
