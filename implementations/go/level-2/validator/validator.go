// Package validator provides composable validation chains.
package validator

// ValidationResult[T] holds the result of a validation.
type ValidationResult[T any] struct {
	ok     bool
	value  T
	errors []string
}

// IsOk returns true if the validation passed.
func (r ValidationResult[T]) IsOk() bool {
	return r.ok
}

// IsErr returns true if the validation failed.
func (r ValidationResult[T]) IsErr() bool {
	return !r.ok
}

// GetValue returns the validated value (only meaningful if IsOk).
func (r ValidationResult[T]) GetValue() T {
	return r.value
}

// GetErrors returns the list of error messages.
func (r ValidationResult[T]) GetErrors() []string {
	return r.errors
}

// GetOrElse returns the value if Ok, or the default if Err.
func (r ValidationResult[T]) GetOrElse(defaultVal T) T {
	if r.ok {
		return r.value
	}
	return defaultVal
}

// Rule is a single validation rule: a predicate and a message generator.
type Rule[T any] struct {
	Check   func(T) bool
	Message func(T) string
}

// NewRule creates a Rule with a static message string.
func NewRule[T any](check func(T) bool, message string) Rule[T] {
	return Rule[T]{
		Check:   check,
		Message: func(T) string { return message },
	}
}

// NewRuleDynamic creates a Rule with a dynamic message function.
func NewRuleDynamic[T any](check func(T) bool, messageFn func(T) string) Rule[T] {
	return Rule[T]{
		Check:   check,
		Message: messageFn,
	}
}

// Validator[T] is a composable validator that collects all errors.
type Validator[T any] struct {
	rules []Rule[T]
}

// New creates a new Validator from the given rules.
// Collects ALL errors (does not short-circuit).
func New[T any](rules ...Rule[T]) *Validator[T] {
	return &Validator[T]{rules: rules}
}

// Validate runs all rules against value, collecting all errors.
func (v *Validator[T]) Validate(value T) ValidationResult[T] {
	var errs []string
	for _, rule := range v.rules {
		if !rule.Check(value) {
			errs = append(errs, rule.Message(value))
		}
	}
	if len(errs) == 0 {
		return ValidationResult[T]{ok: true, value: value}
	}
	return ValidationResult[T]{ok: false, errors: errs}
}

// Call makes Validator callable as a function.
func (v *Validator[T]) Call(value T) ValidationResult[T] {
	return v.Validate(value)
}

// And combines this validator with another, running all rules from both.
func (v *Validator[T]) And(other *Validator[T]) *Validator[T] {
	combined := make([]Rule[T], 0, len(v.rules)+len(other.rules))
	combined = append(combined, v.rules...)
	combined = append(combined, other.rules...)
	return &Validator[T]{rules: combined}
}

// Or returns a validator that passes if EITHER validator passes.
// If both fail, errors from v are returned.
func (v *Validator[T]) Or(other *Validator[T]) *Validator[T] {
	return &Validator[T]{
		rules: []Rule[T]{
			{
				Check: func(val T) bool {
					r1 := v.Validate(val)
					if r1.ok {
						return true
					}
					r2 := other.Validate(val)
					return r2.ok
				},
				Message: func(val T) string {
					return "neither validator passed"
				},
			},
		},
	}
}

// ValidateShortCircuit runs rules and stops at first failure.
func (v *Validator[T]) ValidateShortCircuit(value T) ValidationResult[T] {
	for _, rule := range v.rules {
		if !rule.Check(value) {
			return ValidationResult[T]{
				ok:     false,
				errors: []string{rule.Message(value)},
			}
		}
	}
	return ValidationResult[T]{ok: true, value: value}
}

// Validate is a standalone function for applying multiple validators with short-circuit.
func Validate[T any](value T, validators ...*Validator[T]) ValidationResult[T] {
	for _, v := range validators {
		result := v.Validate(value)
		if !result.ok {
			return result
		}
	}
	return ValidationResult[T]{ok: true, value: value}
}

// ValidateAll collects all errors from all validators.
func ValidateAll[T any](value T, validators ...*Validator[T]) ValidationResult[T] {
	var allErrors []string
	for _, v := range validators {
		result := v.Validate(value)
		if !result.ok {
			allErrors = append(allErrors, result.errors...)
		}
	}
	if len(allErrors) == 0 {
		return ValidationResult[T]{ok: true, value: value}
	}
	return ValidationResult[T]{ok: false, errors: allErrors}
}
