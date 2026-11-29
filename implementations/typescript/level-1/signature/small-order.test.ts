/** Added 29 Nov 2026: with a public key of small order, a fixed signature (R the neutral point,
 *  S = 0) passed for many messages, so an approver listed with such a key (the all-zero key
 *  included) could be impersonated. The shared list is in specs/level-1/signature/small-order-keys.json. */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { verify, smallOrder, publicKey, sign } from './index'

const shared = JSON.parse(readFileSync(join(__dirname, '..', '..', '..', '..', 'specs', 'level-1', 'signature', 'small-order-keys.json'), 'utf8'))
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
