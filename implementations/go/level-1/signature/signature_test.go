package signature

import (
	"strings"
	"testing"
)

// RFC 8032, section 7.1, tests 1 and 2. These keys are public test keys, not secrets.
const (
	sk     = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60"
	pk     = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
	sk2    = "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb"
	pk2    = "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"
	sigA   = "65bbff138b20f7558b31dbc75d90ae68d51fb5f39bbd0d25724929ef509658b25ce917a76a9c5585efab0d193c2d1c9127eacd3af0c88d184a1fc2ec61e6a708"
	sigObj = "732355f894353da179584f13094ad323d063498542ee30ec6beda6b4982cb27c2c493d58eeb548cb221a7df23de0cf94fd07968aea6373d86c620362e6c76508"
)

func flip(h string, i int) string {
	c := "0"
	if h[i] == '0' {
		c = "1"
	}
	return h[:i] + c + h[i+1:]
}

func TestRFC8032(t *testing.T) {
	if p, _ := PublicKey(sk); p != pk {
		t.Errorf("public key 1 = %s", p)
	}
	if s, _ := RawSign(sk, nil); s != "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b" {
		t.Errorf("signature 1 = %s", s)
	}
	if p, _ := PublicKey(sk2); p != pk2 {
		t.Errorf("public key 2 = %s", p)
	}
	if s, _ := RawSign(sk2, []byte{0x72}); s != "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00" {
		t.Errorf("signature 2 = %s", s)
	}
}

func TestSharedVectors(t *testing.T) {
	if s, _ := Sign("a", sk); s != sigA {
		t.Errorf("sign(a) = %s", s)
	}
	if s, _ := Sign(map[string]any{"who": "person:ana"}, sk); s != sigObj {
		t.Errorf("sign(record) = %s", s)
	}
}

func TestVerify(t *testing.T) {
	ana := map[string]any{"who": "person:ana"}
	if !Verify("a", sigA, pk) || !Verify(ana, sigObj, pk) {
		t.Fatal("a good signature must check out")
	}
	s, _ := Sign(map[string]any{"a": 1, "b": 2}, sk)
	if !Verify(map[string]any{"b": 2, "a": 1.0}, s, pk) {
		t.Error("the same content written differently must check out")
	}
	if Verify("b", sigA, pk) || Verify("a", sigA, pk2) || Verify(map[string]any{"who": "person:eve"}, sigObj, pk) {
		t.Error("another value or another key must fail")
	}
	for _, i := range []int{0, 31, 63, 64, 100, 127} {
		if Verify("a", flip(sigA, i), pk) {
			t.Errorf("a signature changed at %d was accepted", i)
		}
	}
}

func TestMalformedIsFalse(t *testing.T) {
	if Verify("a", "", pk) || Verify("a", sigA, "") || Verify("a", strings.ToUpper(sigA), pk) || Verify("a", "zz"+sigA[2:], pk) ||
		Verify(func() {}, sigA, pk) || Verify("a", sigA, strings.Repeat("ff", 32)) {
		t.Fatal("malformed input must be false")
	}
	if _, err := Sign("a", "abc"); err == nil {
		t.Fatal("a bad secret key must be an error")
	}
}

func TestDeterministic(t *testing.T) {
	a, _ := Sign([]any{1, 2}, sk2)
	b, _ := Sign([]any{1, 2}, sk2)
	c, _ := Sign([]any{1, 2}, sk)
	if a != b || a == c {
		t.Fatal("signing must be deterministic and depend on the key")
	}
}
