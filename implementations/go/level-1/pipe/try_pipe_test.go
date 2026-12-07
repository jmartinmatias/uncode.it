package pipe

import (
	"errors"
	"fmt"
	"testing"
)

// TryPipe: a pipe of steps that return an error (the SPEC's error rule).
func TestTryPipe(t *testing.T) {
	ran := []string{}
	note := func(name string, fail bool) func(int) (int, error) {
		return func(x int) (int, error) {
			ran = append(ran, name)
			if fail {
				return x + 100, errors.New(name + " failed")
			}
			return x + 1, nil
		}
	}

	t.Run("a failing step stops the pipe and its error comes out", func(t *testing.T) {
		ran = ran[:0]
		v, err := TryPipe(note("a", false), note("b", true), note("c", false))(0)
		if err == nil || err.Error() != "b failed" {
			t.Fatalf("expected the error of b, got %v", err)
		}
		if v != 0 {
			t.Errorf("expected the zero value beside the error, got %v", v)
		}
		if fmt.Sprint(ran) != "[a b]" {
			t.Errorf("expected a and b to run, got %v", ran)
		}
	})

	t.Run("steps run left to right, each once", func(t *testing.T) {
		v, err := TryPipe(
			func(x int) (int, error) { return x + 1, nil },
			func(x int) (int, error) { return x * 2, nil },
			func(x int) (int, error) { return x - 3, nil },
		)(5)
		if err != nil || v != 9 {
			t.Errorf("expected 9 and no error, got %v, %v", v, err)
		}
		ran = ran[:0]
		v, err = TryPipe(note("a", false), note("c", false))(0)
		if err != nil || v != 2 || fmt.Sprint(ran) != "[a c]" {
			t.Errorf("expected 2 after a and c, got %v, %v, %v", v, err, ran)
		}
	})

	t.Run("an empty pipe changes nothing; a pipe of one step is that step", func(t *testing.T) {
		v, err := TryPipe[string]()("x")
		if err != nil || v != "x" {
			t.Errorf("expected x and no error, got %v, %v", v, err)
		}
		ran = ran[:0]
		n, err := TryPipe(note("only", false))(4)
		if err != nil || n != 5 || fmt.Sprint(ran) != "[only]" {
			t.Errorf("expected 5 after one run, got %v, %v, %v", n, err, ran)
		}
	})

	t.Run("pipes join end to end", func(t *testing.T) {
		a := func(x int) (int, error) { return x + 1, nil }
		b := func(x int) (int, error) {
			if x == 3 {
				return 0, errors.New("three")
			}
			return x * 2, nil
		}
		for x := 0; x < 5; x++ {
			v1, e1 := TryPipe(a, b, a)(x)
			v2, e2 := TryPipe(TryPipe(a, b), TryPipe(a))(x)
			if v1 != v2 || (e1 == nil) != (e2 == nil) {
				t.Errorf("x=%d: one pipe gave %v, %v; joined pipes gave %v, %v", x, v1, e1, v2, e2)
			}
		}
	})

	t.Run("the pipe can be run again and by many at once", func(t *testing.T) {
		p := TryPipe(func(x int) (int, error) { return x + 1, nil }, func(x int) (int, error) { return x * 2, nil })
		done := make(chan bool)
		for i := 0; i < 8; i++ {
			go func(i int) {
				v, err := p(i)
				done <- err == nil && v == (i+1)*2
			}(i)
		}
		for i := 0; i < 8; i++ {
			if !<-done {
				t.Errorf("a run gave a wrong answer")
			}
		}
	})
}
