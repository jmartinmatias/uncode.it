package lens

import (
	"reflect"
	"testing"
)

// Helper to build a deep map from a path.
func mapOf(pairs ...any) map[string]any {
	m := make(map[string]any)
	for i := 0; i < len(pairs)-1; i += 2 {
		m[pairs[i].(string)] = pairs[i+1]
	}
	return m
}

func TestProp(t *testing.T) {
	t.Run("S1: prop get", func(t *testing.T) {
		obj := map[string]any{"name": "JL", "age": 40}
		got := Prop("name").Get(obj)
		if got != "JL" {
			t.Errorf("expected 'JL', got %v", got)
		}
	})

	t.Run("S2: prop set — immutable", func(t *testing.T) {
		obj := map[string]any{"name": "JL", "age": 40}
		obj2 := Prop("name").Set("Nestor", obj)
		if obj2["name"] != "Nestor" {
			t.Errorf("expected obj2.name='Nestor', got %v", obj2["name"])
		}
		if obj["name"] != "JL" {
			t.Errorf("original should not be mutated: expected 'JL', got %v", obj["name"])
		}
	})

	t.Run("S3: modify", func(t *testing.T) {
		obj := map[string]any{"name": "JL", "age": 40}
		result := Prop("age").Modify(func(v any) any { return v.(int) + 1 }, obj)
		if result["age"] != 41 {
			t.Errorf("expected age=41, got %v", result["age"])
		}
		if result["name"] != "JL" {
			t.Errorf("name should be preserved, got %v", result["name"])
		}
	})

	t.Run("S4: compose — deep get", func(t *testing.T) {
		obj := map[string]any{"address": map[string]any{"city": "Waremme"}}
		l := Prop("address").Compose(Prop("city"))
		got := l.Get(obj)
		if got != "Waremme" {
			t.Errorf("expected 'Waremme', got %v", got)
		}
	})

	t.Run("S5: compose — deep set", func(t *testing.T) {
		obj := map[string]any{
			"address": map[string]any{"city": "Waremme", "zip": "4300"},
		}
		l := Prop("address").Compose(Prop("city"))
		result := l.Set("Luxembourg", obj)
		addr := result["address"].(map[string]any)
		if addr["city"] != "Luxembourg" {
			t.Errorf("expected city='Luxembourg', got %v", addr["city"])
		}
		if addr["zip"] != "4300" {
			t.Errorf("zip should be preserved, got %v", addr["zip"])
		}
	})
}

func TestPath(t *testing.T) {
	t.Run("S6: path get", func(t *testing.T) {
		obj := map[string]any{
			"a": map[string]any{
				"b": map[string]any{"c": 42},
			},
		}
		got := Path("a.b.c").Get(obj)
		if got != 42 {
			t.Errorf("expected 42, got %v", got)
		}
	})

	t.Run("S7: path set", func(t *testing.T) {
		obj := map[string]any{
			"a": map[string]any{
				"b": map[string]any{"c": 42, "d": 1},
			},
		}
		result := Path("a.b.c").Set(99, obj)
		ab := result["a"].(map[string]any)["b"].(map[string]any)
		if ab["c"] != 99 {
			t.Errorf("expected c=99, got %v", ab["c"])
		}
		if ab["d"] != 1 {
			t.Errorf("d should be preserved, got %v", ab["d"])
		}
	})

	t.Run("S9: structural sharing — unmodified branches share references", func(t *testing.T) {
		bVal := map[string]any{"y": 2}
		obj := map[string]any{
			"a": map[string]any{"x": 1},
			"b": bVal,
		}
		obj2 := Path("a.x").Set(99, obj)
		// We cannot use != on maps, so we verify via reflect pointer equality:
		// bVal and obj2["b"] should point to the same underlying map.
		got, ok := obj2["b"].(map[string]any)
		if !ok {
			t.Fatal("obj2['b'] is not a map")
		}
		// Both must have the same length and content (shallow copy would also work,
		// but the key requirement from the spec is that the reference is shared).
		if reflect.ValueOf(got).Pointer() != reflect.ValueOf(bVal).Pointer() {
			t.Error("expected obj2.b to share the same reference as obj.b")
		}
	})

	t.Run("S10: missing path on get returns nil", func(t *testing.T) {
		obj := map[string]any{"a": map[string]any{}}
		got := Path("a.b.c").Get(obj)
		if got != nil {
			t.Errorf("expected nil for missing path, got %v", got)
		}
	})

	t.Run("S12: original never mutated on deep set", func(t *testing.T) {
		orig := map[string]any{
			"a": map[string]any{"b": []int{1, 2}},
		}
		origB := orig["a"].(map[string]any)["b"].([]int)
		Path("a.b").Set([]int{3, 4}, orig)
		if !reflect.DeepEqual(orig["a"].(map[string]any)["b"].([]int), origB) {
			t.Error("original was mutated")
		}
	})
}

func TestIndex(t *testing.T) {
	t.Run("S8: index get", func(t *testing.T) {
		slice := []any{10, 20, 30}
		got := Index(1).Get(slice)
		if got != 20 {
			t.Errorf("expected 20, got %v", got)
		}
	})

	t.Run("S8: index set", func(t *testing.T) {
		slice := []any{10, 20, 30}
		result := Index(1).Set(99, slice)
		if result[1] != 99 {
			t.Errorf("expected result[1]=99, got %v", result[1])
		}
		// original unchanged
		if slice[1] != 20 {
			t.Errorf("original should not be mutated, got %v", slice[1])
		}
	})

	t.Run("Index out of range get returns nil", func(t *testing.T) {
		got := Index(10).Get([]any{1, 2, 3})
		if got != nil {
			t.Errorf("expected nil for out-of-range, got %v", got)
		}
	})
}

func TestCustomLens(t *testing.T) {
	t.Run("S11: custom lens get and set", func(t *testing.T) {
		l := NewCustomLens(
			func(obj map[string]any) any {
				items := obj["items"].([]any)
				return len(items)
			},
			func(val any, obj map[string]any) map[string]any {
				out := shallowCopyMap(obj)
				out["count"] = val
				return out
			},
		)
		obj := map[string]any{"items": []any{1, 2, 3}}
		if got := l.Get(obj); got != 3 {
			t.Errorf("expected 3, got %v", got)
		}
		result := l.Set(10, obj)
		if result["count"] != 10 {
			t.Errorf("expected count=10, got %v", result["count"])
		}
		if _, hasItems := result["items"]; !hasItems {
			t.Error("items key should still be present")
		}
	})
}

func TestGenericLens(t *testing.T) {
	t.Run("Generic Get/Set/Modify/Compose", func(t *testing.T) {
		type Address struct{ City string }
		type Person struct {
			Name    string
			Age     int
			Address Address
		}

		nameLens := NewLens[Person, string](
			func(p Person) string { return p.Name },
			func(p Person, v string) Person { p.Name = v; return p },
		)
		ageLens := NewLens[Person, int](
			func(p Person) int { return p.Age },
			func(p Person, v int) Person { p.Age = v; return p },
		)
		addrLens := NewLens[Person, Address](
			func(p Person) Address { return p.Address },
			func(p Person, a Address) Person { p.Address = a; return p },
		)
		cityLens := NewLens[Address, string](
			func(a Address) string { return a.City },
			func(a Address, v string) Address { a.City = v; return a },
		)
		personCityLens := Compose(addrLens, cityLens)

		p := Person{Name: "Alice", Age: 30, Address: Address{City: "Paris"}}

		if Get(nameLens, p) != "Alice" {
			t.Error("Get name failed")
		}

		p2 := Set(nameLens, p, "Bob")
		if p2.Name != "Bob" || p.Name != "Alice" {
			t.Error("Set name failed or mutated original")
		}

		p3 := Modify(ageLens, p, func(a int) int { return a + 1 })
		if p3.Age != 31 || p.Age != 30 {
			t.Error("Modify age failed or mutated original")
		}

		p4 := Set(personCityLens, p, "Lyon")
		if p4.Address.City != "Lyon" || p.Address.City != "Paris" {
			t.Error("Compose set failed or mutated original")
		}
	})
}
