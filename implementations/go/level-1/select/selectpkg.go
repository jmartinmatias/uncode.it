package selectpkg

// Case is a single pattern branch: a predicate and a handler.
type Case struct {
	When func(any) bool
	Then func(any) any
}

// Select returns a function that evaluates cases in order, short-circuiting on
// the first match. If no case matches and a defaultCase is provided, it is called.
// If no case matches and no default, nil is returned.
// Pure: no side effects, no mutation of input.
func Select(cases []Case, defaultCase ...func(any) any) func(any) any {
	return func(input any) any {
		for _, c := range cases {
			if c.When(input) {
				return c.Then(input)
			}
		}
		if len(defaultCase) > 0 {
			return defaultCase[0](input)
		}
		return nil
	}
}
