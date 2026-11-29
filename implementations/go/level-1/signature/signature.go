// Package signature signs a value with a secret key; anyone with the matching public key can
// check it, and cannot forge it. Ed25519 (RFC 8032, Go's crypto/ed25519) over the level 0 hash
// of the value (specs/level-1/signature/SPEC.md).
package signature

import (
	"crypto/ed25519"
	"encoding/hex"
	"errors"
	"math/big"
	"strings"

	"github.com/jmartinmatias/uncode.it/implementations/go/level-0/hash"
)

var errSecret = errors.New("signature: a secret key is 64 hex characters")

func unhex(text string, size int) ([]byte, bool) {
	if len(text) != 2*size || strings.ToLower(text) != text {
		return nil, false
	}
	b, err := hex.DecodeString(text)
	return b, err == nil
}

// MessageOf is what gets signed: the level 0 hash of the value, as 64 ASCII characters.
func MessageOf(value any) ([]byte, error) {
	h, err := hash.Hash(value)
	return []byte(h), err
}

// PublicKey is the public key of a secret key, both as hex.
func PublicKey(secretHex string) (string, error) {
	seed, ok := unhex(secretHex, 32)
	if !ok {
		return "", errSecret
	}
	return hex.EncodeToString(ed25519.NewKeyFromSeed(seed).Public().(ed25519.PublicKey)), nil
}

// RawSign is the plain primitive, for the RFC 8032 vectors.
func RawSign(secretHex string, msg []byte) (string, error) {
	seed, ok := unhex(secretHex, 32)
	if !ok {
		return "", errSecret
	}
	return hex.EncodeToString(ed25519.Sign(ed25519.NewKeyFromSeed(seed), msg)), nil
}

// Sign signs a value with a secret key.
func Sign(value any, secretHex string) (string, error) {
	msg, err := MessageOf(value)
	if err != nil {
		return "", err
	}
	return RawSign(secretHex, msg)
}

// Verify is true only when the signature was made over this value with the secret key of this
// public key. Anything malformed is false, never an error.
// smallOrderY: a public key of small order (eight points: y is 0, 1, p - 1 or one of the two
// below, read mod p, with either sign) is refused. With one, a fixed signature (R the neutral point,
// S = 0) passes for any message, or for one message in four: an approver listed with such a key,
// the all-zero key included, could be impersonated by anyone. RFC 8032 does not forbid these keys;
// libsodium refuses them. Added 29 Nov 2026, in Python, TypeScript and Go alike.
var (
	fieldP      = new(big.Int).Sub(new(big.Int).Lsh(big.NewInt(1), 255), big.NewInt(19))
	smallOrderY = func() []*big.Int {
		ys := []*big.Int{big.NewInt(0), big.NewInt(1), new(big.Int).Sub(fieldP, big.NewInt(1))}
		for _, h := range []string{
			"5fc536d880238b13933c6d305acdfd5f098eff289f4c345b027b2c28f95e826",
			"7a03ac9277fdc74ec6cc392cfa53202a0f67100d760b3cba4fd84d3d706a17c7",
		} {
			y, _ := new(big.Int).SetString(h, 16)
			ys = append(ys, y)
		}
		return ys
	}()
)

// SmallOrder reports whether the 32-byte public key is a point of small order (or reads as one).
func SmallOrder(pub []byte) bool {
	be := make([]byte, len(pub))
	for i := range pub {
		be[len(pub)-1-i] = pub[i]
	}
	if len(be) > 0 {
		be[0] &= 0x7f
	}
	y := new(big.Int).Mod(new(big.Int).SetBytes(be), fieldP)
	for _, s := range smallOrderY {
		if y.Cmp(s) == 0 {
			return true
		}
	}
	return false
}

func Verify(value any, signatureHex, publicHex string) bool {
	sig, ok1 := unhex(signatureHex, 64)
	pub, ok2 := unhex(publicHex, 32)
	msg, err := MessageOf(value)
	if !ok1 || !ok2 || err != nil || SmallOrder(pub) {
		return false
	}
	return ed25519.Verify(ed25519.PublicKey(pub), msg, sig)
}
