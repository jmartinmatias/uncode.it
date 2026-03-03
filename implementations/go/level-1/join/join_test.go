package join

import (
	"fmt"
	"testing"
)

func TestJoin(t *testing.T) {
	tests := []struct {
		name   string
		joiner func(args ...any) any
		input  []any
		want   any
	}{
		{
			name:   "S1: combine two numbers",
			joiner: func(args ...any) any { return args[0].(int) + args[1].(int) },
			input:  []any{10, 20},
			want:   30,
		},
		{
			name: "S2: combine into object",
			joiner: func(args ...any) any {
				return map[string]any{"name": args[0], "age": args[1]}
			},
			input: []any{"JL", 40},
			want:  map[string]any{"name": "JL", "age": 40},
		},
		{
			name:   "S3: single value",
			joiner: func(args ...any) any { return args[0].(int) * 2 },
			input:  []any{5},
			want:   10,
		},
		{
			name:   "S4: empty input",
			joiner: func(args ...any) any { return "default" },
			input:  []any{},
			want:   "default",
		},
		{
			name: "S7: three values",
			joiner: func(args ...any) any {
				return fmt.Sprintf("%v-%v-%v", args[0], args[1], args[2])
			},
			input: []any{"x", "y", "z"},
			want:  "x-y-z",
		},
		{
			name: "S10a: joiner returns slice",
			joiner: func(args ...any) any {
				return []any{args[0], args[1]}
			},
			input: []any{1, "hello"},
			want:  []any{1, "hello"},
		},
		{
			name:   "S10b: joiner returns bool",
			joiner: func(args ...any) any { return args[0].(int) > args[1].(int) },
			input:  []any{5, 3},
			want:   true,
		},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			fn := Join(tt.joiner)
			got := fn(tt.input)
			// compare using fmt for map/slice support
			if fmt.Sprintf("%v", got) != fmt.Sprintf("%v", tt.want) {
				t.Errorf("got %v, want %v", got, tt.want)
			}
		})
	}
}

func TestJoinPanics(t *testing.T) {
	t.Run("S5: joiner throws — join panics", func(t *testing.T) {
		fn := Join(func(args ...any) any { panic("boom") })
		defer func() {
			if r := recover(); r == nil {
				t.Error("expected panic but did not panic")
			}
		}()
		fn([]any{1, 2})
	})
}

func TestJoinPreservesOrder(t *testing.T) {
	t.Run("S8: preserves positional order", func(t *testing.T) {
		fn := Join(func(args ...any) any {
			return fmt.Sprintf("%v,%v", args[0], args[1])
		})
		result := fn([]any{"first", "second"})
		if result != "first,second" {
			t.Errorf("got %v, want first,second", result)
		}
	})
}
