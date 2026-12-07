# SCENARIOS: hash
# ⚠️ HOLDOUT

## S1: Deterministic
- hash(x) called twice gives the same text

## S2: Respects equals
- hash(1) ≡ hash(1.0); hash(0) ≡ hash(-0.0); hash(NaN) ≡ hash(NaN)
- hash({a: 1, b: 2}) ≡ hash({b: 2, a: 1})

## S3: Shape
- 64 characters, each one of 0-9 a-f

## S4: A function has no hash
- hash(x → x) is an error

## S5: SHA-256 itself
- the SHA-256 of the three bytes "abc" is `ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad`

## S6: Shared vectors (the same in every language)
| Value | Canonical encoding | hash |
|---|---|---|
| nothing | `n` | `1b16b1df538ba12dc3f97edbb85caa7050d46c148134290feba80f8236c83db9` |
| true | `t` | `e3b98a4da31a127d4bde6e43033f66ba274cab0eb7eb1c70ec41402bf6273dd8` |
| false | `f` | `252f10c83610ebca1a059c0bae8255eba2f95be4d1d7bcfa89d7248a82d9f111` |
| 0 | `di0` | `594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9` |
| 1 | `di1` | `612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027` |
| -1 | `di-1` | `7eadebe40c38c0aa8e4932b8a83b2dbcc47dfc30ec4e8a3e50e5eeed4e149921` |
| 1.0 | `di1` | `612223e1497fdc9a85bfb92bfc9fb26c02cd58c3598d956d207386ea77ca1027` |
| -0.0 | `di0` | `594cdd4d44336a3b3af1162fc497a9212f155694ba57f07e9ea518277c54e6c9` |
| 0.5 | `dx3fe0000000000000` | `41c49501208f08286c5ccc26f6446c38ac83002cf6e984dfb13d97008ba9761f` |
| -2.5 | `dxc004000000000000` | `9b8d474243120232ea589f07c8a547e81c843a3d46ff30c404511c1d9e126119` |
| nan | `dnan` | `bbec6ee580df2035986c9efb13e0bb1cd3dd46781ba11dd2f86af29abf88ec38` |
| inf | `dinf` | `c5b0c71bd7997d9698ae1436cba567e54c7fd1a2be449fed468c7c83576589a8` |
| -inf | `d-inf` | `3a6f3154f0c7261706bf44ea4b21886822961425cdbb23e1f601492cc34f3be6` |
| 2^53 | `di9007199254740992` | `9178a7eb4d6185b311ac02e50d0f5c9bb0df22a319cede0a7223b1496b0a9a82` |
| 1e300 | `di100000000000000005250476025520442024870...` | `d893d209719d8cb003b8c679220b12d30f000b9844ec3087d4e819a949684031` |
| empty text | `s0:` | `fb912574cecad54c6a0bc75b46172350b6374929d602d5fbcb4ca0ec831fd532` |
| a | `s1:a` | `e34d1fb77f49bbb61fc021a215de81cfc20d1bc08b902d51638e62ddd44e50eb` |
| e acute | `s2:é` | `0566c2f70ee0c7b722fdbd0dae5e0e79e0e84ab169d7956b688da7823e471650` |
| emoji | `s4:😀` | `81509bcc027debace3d85bf16263e065852bf1b58825c19c0a06e04a88d63a24` |
| empty list | `l0:` | `0db2e8105005bd716261bab87ab0dafb638c42e4ff9c41bec5c39a735053dfc8` |
| mixed list | `l3:di1s1:an` | `1f5592de1caf1a767db39d3cd59ac007c377f86abd5671fc62aed1485a870e41` |
| empty object | `o0:` | `6ca6486412ffd97e14bd93d83faa44cc5b39ddf8a945875c3dc9192193db2bad` |
| object | `o2:s1:al1:ts1:bdi1` | `b723bf4f504f78728c9554c8de65acfd4a207e1245f04cde0f5ae5efa11dfec2` |
| nested | `o2:s1:kl2:o1:s1:xdx3fe0000000000000l0:s4:...` | `ae58d9582bfd88f9e0ebe68460b55a9db4a4511a39534f25986e6b627dae4d66` |

## S7: A value nested too deep (the limit is 200)
| Value | Hash |
|---|---|
| the text `a` under 200 lists | `b2ed7a62a3d47f48570ff6dc5c5d731f1f9dbd31aa0956ba53b8da680e167e1b` |
| the text `a` under 200 objects, each with the one key `k` | `ee41e890d3f3595955b6183ae04b06d5c96dfb43a0174de07b6d7e3c086da22d` |
| an empty list under 199 lists | `691dcd5da5ba0394ba9cd31027d61e7d1d78ff280457c6b10a87b1233ceae73e` |
- anything under 201, 202, 480, 600, 1001 or 100000 lists or objects, and an empty list under 200 lists, is refused with an error that names the limit
- a list or an object that holds itself is refused the same way
