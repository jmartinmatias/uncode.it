/** Added 29 Nov 2026: with a public key of small order, a fixed signature (R the neutral point,
 *  S = 0) passed for many messages, so an approver listed with such a key (the all-zero key
 *  included) could be impersonated. The shared list is in specs/level-1/signature/small-order-keys.json. */
import { verify, holds, smallOrder, messageOf, publicKey, sign } from './index'

// The list of specs/level-1/signature/small-order-keys.json, written out here: the published package
// runs this test without the specs folder.
const shared = {
  'keys': [
    '0000000000000000000000000000000000000000000000000000000000000000',
    '0000000000000000000000000000000000000000000000000000000000000080',
    'edffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f',
    'edffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff',
    '0100000000000000000000000000000000000000000000000000000000000000',
    '0100000000000000000000000000000000000000000000000000000000000080',
    'eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f',
    'eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff',
    'ecffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f',
    'ecffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff',
    '26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc05',
    '26e8958fc2b227b045c3f489f2ef98f0d5dfac05d3c63339b13802886d53fc85',
    'c7176a703d4dd84fba3c0b760d10670f2a2053fa2c39ccc64ec7fd7792ac037a',
    'c7176a703d4dd84fba3c0b760d10670f2a2053fa2c39ccc64ec7fd7792ac03fa'
  ],
  'forged': '01000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000'
}
let failed = 0
for (const key of shared.keys as string[]) {
  if (!smallOrder(Buffer.from(key, 'hex'))) { failed++; console.log('not seen as small order:', key) }
  for (let i = 0; i < 40; i++) if (verify(`approve wire ${i}`, shared.forged, key)) { failed++; console.log('forged accepted:', key, i); break }
}
const secret = '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60' // RFC 8032 test key 1
const pub = publicKey(secret)
if (smallOrder(Buffer.from(pub, 'hex')) || !verify('hello', sign('hello', secret), pub)) { failed++; console.log('an ordinary key broke') }
// Edge cases, the same verdict in every language (specs/level-1/signature/edge-signatures.json,
// written out here for the published package). Added 29 Nov 2026.
const edgeValue = "approve wire 9000"
const edge: Array<{ name: string; public: string; signature: string; valid: boolean }> = [
    {
        "name": "valid signature",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "3b36dba60aafffce9ecb4b4326a48bd1eafe74a5f5c760c6b9b072f293550e04dc12602a416f738cc5fc3c0a20110f16b72320f77bcb467d8fe847083eca5b04",
        "valid": true
    },
    {
        "name": "S + L",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "3b36dba60aafffce9ecb4b4326a48bd1eafe74a5f5c760c6b9b072f293550e04c9e655875bd285e49b9934adfe0aee2ab72320f77bcb467d8fe847083eca5b14",
        "valid": false
    },
    {
        "name": "R neutral, canonical",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "0100000000000000000000000000000000000000000000000000000000000000f277ee04ab5d39db2ac2d65ff907eb60b1adfc75d692fe72930f0d361209820d",
        "valid": true
    },
    {
        "name": "R neutral, sign bit set",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "01000000000000000000000000000000000000000000000000000000000000806ed16856cad97f929473d5ecf1e171fa6a1577b7efbceb6f5d1f5cfef13b7c00",
        "valid": false
    },
    {
        "name": "R neutral, y + p",
        "public": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
        "signature": "eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7fc53ebff02626330c05d72823c0964e5f9af35ed69c2f900cdee8b0e77d77ea0d",
        "valid": false
    }
]
for (const c of edge) if (verify(edgeValue, c.signature, c.public) !== c.valid) { failed++; console.log('edge case wrong:', c.name) }
// Node's own check says no to "R neutral, canonical" since versions 24.19 and 26.5 (BUGS.md row 693), so what
// Node refuses is worked out by the brick. That part is asked directly here: whichever Node runs this test,
// the brick must know the answer without it. Added 25 Dec 2026.
const bytes = (hex: string) => Buffer.from(hex, 'hex')
for (const c of edge) if (holds(bytes(c.public), messageOf(edgeValue), bytes(c.signature)) !== c.valid) { failed++; console.log('edge case wrong without Node:', c.name) }
for (let i = 0; i < 25; i++) {
  const key = i.toString(16).padStart(2, '0').repeat(32), good = bytes(sign({ i }, key)), its = bytes(publicKey(key)), message = messageOf({ i })
  const bent = Buffer.from(good), other = messageOf({ i: i + 1 })
  bent[(i * 7) % 64] ^= 1 << i % 8
  if (!holds(its, message, good) || holds(its, message, bent) || holds(its, other, good) || holds(bytes(pub), message, good)) { failed++; console.log('wrong without Node: key', i) }
}
console.log(failed === 0 ? `small-order keys: ${shared.keys.length} refused, ordinary key fine` : `${failed} failed`)
if (failed) process.exit(1)
