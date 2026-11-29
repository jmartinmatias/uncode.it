// Added 29 Nov 2026: with a public key of small order, a fixed signature (R the neutral point,
// S = 0) passed for many messages, so an approver listed with such a key (the all-zero key
// included) could be impersonated. The shared list is in specs/level-1/signature/small-order-keys.json.
package signature

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"testing"
)

func TestEverySmallOrderKeyIsRefused(t *testing.T) {
	data, err := os.ReadFile(filepath.Join("..", "..", "..", "..", "specs", "level-1", "signature", "small-order-keys.json"))
	if err != nil {
		t.Fatal(err)
	}
	var shared struct {
		Keys   []string `json:"keys"`
		Forged string   `json:"forged"`
	}
	if err := json.Unmarshal(data, &shared); err != nil {
		t.Fatal(err)
	}
	for _, key := range shared.Keys {
		raw, _ := hex.DecodeString(key)
		if !SmallOrder(raw) {
			t.Errorf("not seen as small order: %s", key)
		}
		for i := 0; i < 40; i++ {
			if Verify(fmt.Sprintf("approve wire %d", i), shared.Forged, key) {
				t.Errorf("forged signature accepted for %s", key)
				break
			}
		}
	}
}

// Edge cases, the same verdict in every language (specs/level-1/signature/edge-signatures.json).
func TestEdgeSignaturesGetTheSharedVerdict(t *testing.T) {
	data, err := os.ReadFile(filepath.Join("..", "..", "..", "..", "specs", "level-1", "signature", "edge-signatures.json"))
	if err != nil {
		t.Fatal(err)
	}
	var shared struct {
		Value string `json:"value"`
		Cases []struct {
			Name      string `json:"name"`
			Public    string `json:"public"`
			Signature string `json:"signature"`
			Valid     bool   `json:"valid"`
		} `json:"cases"`
	}
	if err := json.Unmarshal(data, &shared); err != nil {
		t.Fatal(err)
	}
	for _, c := range shared.Cases {
		if Verify(shared.Value, c.Signature, c.Public) != c.Valid {
			t.Errorf("%s: want %v", c.Name, c.Valid)
		}
	}
}
