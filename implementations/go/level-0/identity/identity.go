package identity

// Identity returns its input unchanged. Works with any type.
func Identity[T any](x T) T {
	return x
}
