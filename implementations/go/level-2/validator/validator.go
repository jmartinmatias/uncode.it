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
type Validator[T any] struct {
	rules []Rule[T]
}

// New creates a Validator from the given rules.
func New[T any](rules ...Rule[T]) *Validator[T] {
	return &Validator[T]{rules: rules}
}

// Validate runs all rules against value, collecting every error.
func (v *Validator[T]) Validate(value T) ValidationResult[T] {
	var errs []string
	for _, r := range v.rules {
		if !r.Check(value) {
			errs = append(errs, r.Message(value))
		}
	}
	if len(errs) > 0 {
		return ValidationResult[T]{errors: errs}
	}
	return ValidationResult[T]{ok: true, value: value}
}

// Call is an alias for Validate, making Validator usable as a function.
func (v *Validator[T]) Call(value T) ValidationResult[T] {
	return v.Validate(value)
}

// ValidateShortCircuit stops at the first failing rule.
func (v *Validator[T]) ValidateShortCircuit(value T) ValidationResult[T] {
	for _, r := range v.rules {
		if !r.Check(value) {
			return ValidationResult[T]{errors: []string{r.Message(value)}}
		}
	}
	return ValidationResult[T]{ok: true, value: value}
}

// And combines this validator with another, running all rules from both.
func (v *Validator[T]) And(other *Validator[T]) *Validator[T] {
	combined := make([]Rule[T], 0, len(v.rules)+len(other.rules))
	combined = append(combined, v.rules...)
	combined = append(combined, other.rules...)
	return &Validator[T]{rules: combined}
}

// Or returns a validator that passes if either validator passes.
// If both fail, returns "neither validator passed".
func (v *Validator[T]) Or(other *Validator[T]) *Validator[T] {
	return &Validator[T]{
		rules: []Rule[T]{
			{
				Check: func(val T) bool {
					return v.Validate(val).ok || other.Validate(val).ok
				},
				Message: func(T) string { return "neither validator passed" },
			},
		},
	}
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
