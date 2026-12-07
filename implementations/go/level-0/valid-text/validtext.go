// Package validtext says whether text is valid Unicode, and repairs text that is not in the one
// way every language of this library does (specs/level-0/valid-text/SPEC.md; proofs in
// proofs/lean/Uncode/Level0.lean, valid_text_*).
//
// Go text is bytes. Text is valid when its bytes are valid UTF-8: no byte that starts nothing, no
// sequence cut short, none longer than it need be, no surrogate (D800 to DFFF) and nothing above
// 10FFFF. A lone surrogate, which a JSON escape such as "\ud800" gives in other languages, never
// reaches Go code: Go's JSON reader has already made it U+FFFD.
package validtext

import "unicode/utf8"

// MaxDepth is how deep ValidValue looks into a value. What lies deeper is taken as valid.
const MaxDepth = 1000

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

// ValidValue is false when v is, or holds anywhere inside it (an item of a []any, a key or a value
// of a map[string]any), text that is not valid. Anything else holds no text. It looks MaxDepth
// levels down and no further, so that a value that holds itself ends.
func ValidValue(v any) bool {
	return validValue(v, 0)
}

func validValue(v any, depth int) bool {
	if depth > MaxDepth {
		return true
	}
	switch x := v.(type) {
	case string:
		return Valid(x)
	case []any:
		for _, item := range x {
			if !validValue(item, depth+1) {
				return false
			}
		}
	case map[string]any:
		for k, item := range x {
			if !Valid(k) || !validValue(item, depth+1) {
				return false
			}
		}
	}
	return true
}
