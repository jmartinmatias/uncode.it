// Package validtext says whether text is valid Unicode, and repairs text that is not in the one
// way every language of this library does (specs/level-0/valid-text/SPEC.md; proofs in
// proofs/lean/Uncode/Level0.lean, valid_text_*).
//
// Go text is bytes. Text is valid when its bytes are valid UTF-8: no byte that starts nothing, no
// sequence cut short, none longer than it need be, no surrogate (D800 to DFFF) and nothing above
// 10FFFF. A lone surrogate, which a JSON escape such as "\ud800" gives in other languages, never
// reaches Go code: Go's JSON reader has already made it U+FFFD.
package validtext

import (
	"reflect"
	"unicode/utf8"
)

// MaxDepth is how many lists and objects may lie one inside the other in a value. A value nested
// deeper is refused, here and by hash, in every language. (7 Dec 2026: until then ValidValue
// looked 1000 levels down and took what lay deeper as valid, so text that is not valid got
// through, and Python stopped with a RecursionError near 490 levels.) 200 is what the hash of
// every language takes with room to spare: Python's, the narrowest, takes 490.
const MaxDepth = 200

// Valid reports whether the text is valid UTF-8.
func Valid(text string) bool {
	return utf8.ValidString(text)
}

// Repaired is the text with each byte that is not part of valid UTF-8 read as U+FFFD, one U+FFFD
// for each such byte. Valid text comes back as it is. This is how Go's JSON writer stores such
// text, so a text and its repair are the same text once saved and read back.
func Repaired(text string) string {
	if utf8.ValidString(text) {
		return text
	}
	return string([]rune(text))
}

// TooDeep reports whether v holds more than limit lists and objects ([]any, map[string]any) one
// inside the other. A value that holds itself is too deep: it never ends. The walk keeps its own
// count and its own list of what is left to look at, so it cannot overflow the stack, however deep
// v is.
func TooDeep(v any, limit int) bool {
	return !checked(v, limit, false)
}

// ValidValue is true exactly when v is not too deep (TooDeep, with MaxDepth) and every text in it
// (an item of a []any, a key or a value of a map[string]any) is valid. Anything else holds no
// text. So a value this accepts holds no text that is not valid, at any depth
// (valid_text_value_checked_cannot_miss).
func ValidValue(v any) bool {
	return checked(v, MaxDepth, true)
}

// ValidValueWithin is ValidValue with a limit of the caller's own.
func ValidValueWithin(v any, limit int) bool {
	return checked(v, limit, true)
}

// which names one list or object: where it lies in memory, and for a list how many items it has
// (two lists can begin at the same place and differ in length). -1 for an object.
type which struct {
	at    uintptr
	items int
}

type place struct {
	v     any
	depth int
}

// checked is the one walk of TooDeep and of ValidValue: false when a list or object lies deeper
// than limit, or, when texts is set, when a text is not valid.
func checked(v any, limit int, texts bool) bool {
	entered := map[which]int{} // a list or object -> the greatest depth at which it has been entered
	todo := []place{{v, 0}}
	for len(todo) > 0 {
		p := todo[len(todo)-1]
		todo = todo[:len(todo)-1]
		switch x := p.v.(type) {
		case string:
			if texts && !Valid(x) {
				return false
			}
		case []any:
			if p.depth >= limit {
				return false
			}
			if len(x) == 0 {
				continue
			}
			w := which{reflect.ValueOf(x).Pointer(), len(x)}
			if d, seen := entered[w]; seen && d >= p.depth { // looked into before, at least as deep down as now
				continue
			}
			entered[w] = p.depth
			for _, item := range x {
				if s, isText := item.(string); !isText {
					todo = append(todo, place{item, p.depth + 1})
				} else if texts && !Valid(s) {
					return false
				}
			}
		case map[string]any:
			if p.depth >= limit {
				return false
			}
			if len(x) == 0 {
				continue
			}
			w := which{reflect.ValueOf(x).Pointer(), -1}
			if d, seen := entered[w]; seen && d >= p.depth {
				continue
			}
			entered[w] = p.depth
			for k, item := range x {
				if texts && !Valid(k) {
					return false
				}
				if s, isText := item.(string); !isText {
					todo = append(todo, place{item, p.depth + 1})
				} else if texts && !Valid(s) {
					return false
				}
			}
		}
	}
	return true
}
