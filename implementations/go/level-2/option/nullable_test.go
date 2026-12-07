package option

import "testing"

// In Go the value that may be null is a pointer: nil is null.
func TestFromNullable(t *testing.T) {
	five := 5
	t.Run("nil gives None, anything else is wrapped as it is", func(t *testing.T) {
		if !IsNone(FromNullable[int](nil)) {
			t.Errorf("expected None for nil")
		}
		o := FromNullable(&five)
		if !IsSome(o) || Unwrap(o) != &five {
			t.Errorf("expected Some holding the same pointer")
		}
		zero, empty := 0, ""
		if !IsSome(FromNullable(&zero)) || !IsSome(FromNullable(&empty)) {
			t.Errorf("a pointer to zero or to empty text is a value")
		}
	})

	t.Run("S9: Some(nil) is a Some; FromNullable is what turns nil into None", func(t *testing.T) {
		if !IsSome(Some[*int](nil)) || !IsNone(FromNullable[int](nil)) {
			t.Errorf("Some(nil) must be a Some and FromNullable(nil) a None")
		}
	})

	t.Run("FromNullable then ToNullable gives the value back", func(t *testing.T) {
		for _, p := range []*int{nil, &five} {
			if ToNullable(FromNullable(p)) != p {
				t.Errorf("round trip changed %v", p)
			}
		}
	})

	t.Run("the other way round loses only a wrapped nil", func(t *testing.T) {
		same := func(a, b Option[*int]) bool {
			return EqualsFunc(a, b, func(x, y *int) bool { return x == y })
		}
		for _, o := range []Option[*int]{None[*int](), Some[*int](nil), Some(&five)} {
			back := FromNullable(ToNullable(o))
			wrappedNil := IsSome(o) && Unwrap(o) == nil
			if same(back, o) == wrappedNil {
				t.Errorf("round trip of %v: same=%v, wrapped nil=%v", o, same(back, o), wrappedNil)
			}
		}
		if ToNullable(None[*int]()) != nil || ToNullable(Some[*int](nil)) != nil {
			t.Errorf("None and Some(nil) both give nil")
		}
	})
}
