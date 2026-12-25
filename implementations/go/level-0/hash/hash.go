// Package hash gives a fingerprint of a value: 64 hex characters, the same for equal values and
// the same in every language. It is SHA-256 over a canonical encoding (specs/level-0/hash/SPEC.md).
package hash

import (
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"math"
	"math/big"
	"sort"
	"strconv"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/validtext"
)

func appendFloat(out []byte, x float64) []byte {
	switch {
	case math.IsNaN(x):
		return append(out, "dnan"...)
	case math.IsInf(x, 1):
		return append(out, "dinf"...)
	case math.IsInf(x, -1):
		return append(out, "d-inf"...)
	case x == math.Floor(x):
		if math.Abs(x) < 1<<53 {
			return strconv.AppendInt(append(out, "di"...), int64(x), 10)
		}
		whole, _ := new(big.Float).SetFloat64(x).Int(nil)
		return append(append(out, "di"...), whole.String()...)
	}
	return fmt.Appendf(out, "dx%016x", math.Float64bits(x))
}

func appendText(out []byte, s string) []byte {
	s = validText(s)
	out = strconv.AppendInt(append(out, 's'), int64(len(s)), 10)
	return append(append(out, ':'), s...)
}

// validText is the text as Go's JSON writer stores it: each byte that is not part of valid UTF-8
// becomes U+FFFD. Until 29 Nov 2026 the raw bytes were hashed, so a log holding such text (Latin-1,
// say) checked out until it was saved and read back, and then its link was broken. It is also what
// TypeScript, Python and lunna do with a lone surrogate. (7 Dec 2026: the repair is the level 0
// brick valid-text, which hash, record and the keeper now share.)
func validText(s string) string {
	return validtext.Repaired(s)
}

// ErrTooDeep is returned for a value nested deeper than validtext.MaxDepth lists and objects.
var ErrTooDeep = fmt.Errorf("hash: a value nested deeper than %d lists and objects has no canonical encoding", validtext.MaxDepth)

// Canonical returns the canonical encoding of a value: equal values give equal bytes.
// It accepts nil, booleans, every integer and float type, strings, []any and map[string]any,
// nested no deeper than validtext.MaxDepth.
func Canonical(v any) ([]byte, error) {
	return appendTo(nil, v, validtext.MaxDepth)
}

// appendTo writes the encoding of v after what is there already. (25 Dec 2026: every value was written
// to bytes of its own, and copied once for each list and object it lies in.)
//
// room is how many more lists and objects may lie inside one another from here down. (7 Dec 2026:
// there was no count, so a value that holds itself ended the process with a stack overflow, which
// nothing can catch, and Python stopped with a RecursionError about 490 levels down.)
func appendTo(out []byte, v any, room int) ([]byte, error) {
	switch x := v.(type) {
	case nil:
		return append(out, 'n'), nil
	case bool:
		if x {
			return append(out, 't'), nil
		}
		return append(out, 'f'), nil
	case int:
		return strconv.AppendInt(append(out, "di"...), int64(x), 10), nil
	case int8:
		return strconv.AppendInt(append(out, "di"...), int64(x), 10), nil
	case int16:
		return strconv.AppendInt(append(out, "di"...), int64(x), 10), nil
	case int32:
		return strconv.AppendInt(append(out, "di"...), int64(x), 10), nil
	case int64:
		return strconv.AppendInt(append(out, "di"...), int64(x), 10), nil
	case uint:
		return strconv.AppendUint(append(out, "di"...), uint64(x), 10), nil
	case uint8:
		return strconv.AppendUint(append(out, "di"...), uint64(x), 10), nil
	case uint16:
		return strconv.AppendUint(append(out, "di"...), uint64(x), 10), nil
	case uint32:
		return strconv.AppendUint(append(out, "di"...), uint64(x), 10), nil
	case uint64:
		return strconv.AppendUint(append(out, "di"...), uint64(x), 10), nil
	case float32:
		return appendFloat(out, float64(x)), nil
	case float64:
		return appendFloat(out, x), nil
	case string:
		return appendText(out, x), nil
	case []any:
		if room <= 0 {
			return nil, ErrTooDeep
		}
		out = append(strconv.AppendInt(append(out, 'l'), int64(len(x)), 10), ':')
		var err error
		for _, item := range x {
			if out, err = appendTo(out, item, room-1); err != nil {
				return nil, err
			}
		}
		return out, nil
	case map[string]any:
		if room <= 0 {
			return nil, ErrTooDeep
		}
		keys, err := inOrder(x)
		if err != nil {
			return nil, err
		}
		out = append(strconv.AppendInt(append(out, 'o'), int64(len(x)), 10), ':')
		for _, k := range keys {
			if out, err = appendTo(appendText(out, k), x[k], room-1); err != nil {
				return nil, err
			}
		}
		return out, nil
	}
	return nil, fmt.Errorf("hash: a %T has no canonical encoding", v)
}

// inOrder is the names of an object in the order of their bytes, each read as validText reads it.
func inOrder(x map[string]any) ([]string, error) {
	keys, valid := make([]string, 0, len(x)), true
	for k := range x {
		keys, valid = append(keys, k), valid && validtext.Valid(k)
	}
	if valid {
		sort.Strings(keys)
		return keys, nil
	}
	sort.Slice(keys, func(i, j int) bool { return validText(keys[i]) < validText(keys[j]) })
	for i := 1; i < len(keys); i++ {
		if validText(keys[i-1]) == validText(keys[i]) {
			// two keys that differ only in bytes that are not UTF-8 would be written as the same bytes twice (30 Nov 2026)
			return nil, fmt.Errorf("hash: two keys of an object are the same text once a byte that is not UTF-8 is read as U+FFFD")
		}
	}
	return keys, nil
}

// Hash returns the SHA-256 fingerprint of a value as 64 lowercase hex characters.
func Hash(v any) (string, error) {
	b, err := Canonical(v)
	if err != nil {
		return "", err
	}
	sum := sha256.Sum256(b)
	return hex.EncodeToString(sum[:]), nil
}
