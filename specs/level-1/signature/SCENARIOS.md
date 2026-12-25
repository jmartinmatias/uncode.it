# SCENARIOS: signature
# ⚠️ HOLDOUT

The keys below are the published test keys of RFC 8032, section 7.1. They are not secrets.
- secret 1: `9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60`, public 1: `d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a`
- secret 2: `4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb`, public 2: `3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c`

## S1: RFC 8032 vectors (the raw algorithm, before hashing the value)
- public_key(secret 1) is public 1; the signature of the empty message starts `e5564300c360ac72` and ends `438e7a100b`
- public_key(secret 2) is public 2; the signature of the one byte 0x72 starts `92a009a9f0d4cab8` and ends `12bb0c00`

## S2: Round trip
- verify("a", sign("a", secret 1), public 1) is true

## S3: Same content, written differently
- a signature of {a: 1, b: 2} verifies for {b: 2, a: 1.0}

## S4: Wrong value, wrong key, changed signature
- the signature of "a" does not verify for "b", nor under public 2
- flip one hex character at position 0, 31, 63, 64, 100 or 127: false each time

## S5: Malformed input is false, not an error
- empty signature, empty key, uppercase hex, non-hex characters, a number in place of text, a function as the value

## S6: Deterministic
- signing [1, 2] twice with secret 2 gives the same text; with secret 1, a different one

## S7: A bad secret is an error
- sign("a", "abc") fails

## S9: The same answer on every machine
- each case of the list `edge` in the TypeScript test `small-order.test.ts` gets the answer written there, also when Node is not asked (TypeScript: `holds`)

## S8: Shared vectors (the same in every language), signed with secret 1
| Value | signature |
|---|---|
| "a" | `65bbff138b20f7558b31dbc75d90ae68d51fb5f39bbd0d25724929ef509658b25ce917a76a9c5585efab0d193c2d1c9127eacd3af0c88d184a1fc2ec61e6a708` |
| {who: "person:ana"} | `732355f894353da179584f13094ad323d063498542ee30ec6beda6b4982cb27c2c493d58eeb548cb221a7df23de0cf94fd07968aea6373d86c620362e6c76508` |
