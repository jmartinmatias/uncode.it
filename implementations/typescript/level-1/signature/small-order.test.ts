/** Added 29 Nov 2026: with a public key of small order, a fixed signature (R the neutral point,
 *  S = 0) passed for many messages, so an approver listed with such a key (the all-zero key
 *  included) could be impersonated. The shared list is in specs/level-1/signature/small-order-keys.json. */
import { verify, smallOrder, publicKey, sign } from './index'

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
console.log(failed === 0 ? `small-order keys: ${shared.keys.length} refused, ordinary key fine` : `${failed} failed`)
if (failed) process.exit(1)
