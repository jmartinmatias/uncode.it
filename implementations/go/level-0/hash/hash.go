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

func floatBytes(x float64) []byte {
	switch {
	case math.IsNaN(x):
		return []byte("dnan")
	case math.IsInf(x, 1):
		return []byte("dinf")
	case math.IsInf(x, -1):
		return []byte("d-inf")
	case x == math.Floor(x):
		whole, _ := new(big.Float).SetFloat64(x).Int(nil)
		return []byte("di" + whole.String())
	}
	return []byte(fmt.Sprintf("dx%016x", math.Float64bits(x)))
}

// validText is the text as Go's JSON writer stores it: each byte that is not part of valid UTF-8
// becomes U+FFFD. Until 29 Nov 2026 the raw bytes were hashed, so a log holding such text (Latin-1,
// say) checked out until it was saved and read back, and then its link was broken. It is also what
// TypeScript, Python and lunna do with a lone surrogate. (7 Dec 2026: the repair is the level 0
// brick valid-text, which hash, record and the keeper now share.)
func validText(s string) string {
	return validtext.Repaired(s)
}

// Canonical returns the canonical encoding of a value: equal values give equal bytes.
// It accepts nil, booleans, every integer and float type, strings, []any and map[string]any.
func Canonical(v any) ([]byte, error) {
	switch x := v.(type) {
	case nil:
		return []byte("n"), nil
	case bool:
		if x {
			return []byte("t"), nil
		}
		return []byte("f"), nil
	case int:
		return []byte("di" + strconv.FormatInt(int64(x), 10)), nil
	case int8:
		return []byte("di" + strconv.FormatInt(int64(x), 10)), nil
	case int16:
		return []byte("di" + strconv.FormatInt(int64(x), 10)), nil
	case int32:
		return []byte("di" + strconv.FormatInt(int64(x), 10)), nil
	case int64:
		return []byte("di" + strconv.FormatInt(x, 10)), nil
	case uint:
		return []byte("di" + strconv.FormatUint(uint64(x), 10)), nil
	case uint8:
		return []byte("di" + strconv.FormatUint(uint64(x), 10)), nil
	case uint16:
		return []byte("di" + strconv.FormatUint(uint64(x), 10)), nil
	case uint32:
		return []byte("di" + strconv.FormatUint(uint64(x), 10)), nil
	case uint64:
		return []byte("di" + strconv.FormatUint(x, 10)), nil
	case float32:
		return floatBytes(float64(x)), nil
	case float64:
		return floatBytes(x), nil
	case string:
		x = validText(x)
		return append([]byte("s"+strconv.Itoa(len(x))+":"), x...), nil
	case []any:
		out := []byte("l" + strconv.Itoa(len(x)) + ":")
		for _, item := range x {
			b, err := Canonical(item)
			if err != nil {
				return nil, err
			}
			out = append(out, b...)
		}
		return out, nil
	case map[string]any:
		keys := make([]string, 0, len(x))
		for k := range x {
			keys = append(keys, k)
		}
		sort.Slice(keys, func(i, j int) bool { return validText(keys[i]) < validText(keys[j]) })
		for i := 1; i < len(keys); i++ {
			if validText(keys[i-1]) == validText(keys[i]) {
				// two keys that differ only in bytes that are not UTF-8 would be written as the same bytes twice (30 Nov 2026)
				return nil, fmt.Errorf("hash: two keys of an object are the same text once a byte that is not UTF-8 is read as U+FFFD")
			}
		}
		out := []byte("o" + strconv.Itoa(len(x)) + ":")
		for _, k := range keys {
			kb, _ := Canonical(k)
			vb, err := Canonical(x[k])
			if err != nil {
				return nil, err
			}
			out = append(append(out, kb...), vb...)
		}
		return out, nil
	}
	return nil, fmt.Errorf("hash: a %T has no canonical encoding", v)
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
