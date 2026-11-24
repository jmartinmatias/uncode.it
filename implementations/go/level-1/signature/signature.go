// Package signature signs a value with a secret key; anyone with the matching public key can
// check it, and cannot forge it. Ed25519 (RFC 8032, Go's crypto/ed25519) over the level 0 hash
// of the value (specs/level-1/signature/SPEC.md).
package signature

import (
	"crypto/ed25519"
	"encoding/hex"
	"errors"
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
func Verify(value any, signatureHex, publicHex string) bool {
	sig, ok1 := unhex(signatureHex, 64)
	pub, ok2 := unhex(publicHex, 32)
	msg, err := MessageOf(value)
	if !ok1 || !ok2 || err != nil {
		return false
	}
	return ed25519.Verify(ed25519.PublicKey(pub), msg, sig)
}
