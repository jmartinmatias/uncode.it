/**
 * signature — Holdout Scenario Tests
 */
import { publicKey, sign, verify, rawSign } from './index';

let passed = 0;
let failed = 0;

function test(name: string, fn: () => boolean) {
  try {
    if (fn()) {
      console.log(`✅ ${name}`);
      passed++;
    } else {
      console.log(`❌ ${name}`);
      failed++;
    }
  } catch (e) {
    console.log(`❌ ${name} — ${(e as Error).message}`);
    failed++;
  }
}

// RFC 8032, section 7.1, tests 1 and 2. These keys are public test keys, not secrets.
const SK = '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60', PK = 'd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a';
const SK2 = '4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb', PK2 = '3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c';
const SIG_A = '65bbff138b20f7558b31dbc75d90ae68d51fb5f39bbd0d25724929ef509658b25ce917a76a9c5585efab0d193c2d1c9127eacd3af0c88d184a1fc2ec61e6a708';
const SIG_OBJ = '732355f894353da179584f13094ad323d063498542ee30ec6beda6b4982cb27c2c493d58eeb548cb221a7df23de0cf94fd07968aea6373d86c620362e6c76508';
const flip = (hex: string, i: number): string => hex.slice(0, i) + (hex[i] === '0' ? '1' : '0') + hex.slice(i + 1);

test('RFC 8032 test 1: public key and signature of the empty message', () => publicKey(SK) === PK &&
  rawSign(SK, Buffer.alloc(0)) === 'e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b');
test('RFC 8032 test 2: one byte', () => publicKey(SK2) === PK2 &&
  rawSign(SK2, Buffer.from('72', 'hex')) === '92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00');
test('shared vector: the signature of "a"', () => sign('a', SK) === SIG_A);
test('shared vector: the signature of a record', () => sign({ who: 'person:ana' }, SK) === SIG_OBJ);
test('a signature checks out with its public key', () => verify('a', SIG_A, PK) && verify({ who: 'person:ana' }, SIG_OBJ, PK));
test('the same content written differently still checks out', () => verify({ b: 2, a: 1.0 }, sign({ a: 1, b: 2 }, SK), PK));
test('another value, another key or a changed signature fails', () => !verify('b', SIG_A, PK) && !verify('a', SIG_A, PK2) &&
  [0, 31, 63, 64, 100, 127].every((i) => !verify('a', flip(SIG_A, i), PK)));
test('a signature for one value does not fit another', () => !verify({ who: 'person:eve' }, SIG_OBJ, PK));
test('malformed input is false, not an error', () => !verify('a', '', PK) && !verify('a', SIG_A, '') && !verify('a', SIG_A.toUpperCase(), PK) &&
  !verify('a', 'zz' + SIG_A.slice(2), PK) && !verify('a', null, PK) && !verify('a', SIG_A, 7) && !verify(() => 1, SIG_A, PK) && !verify('a', SIG_A, 'ff'.repeat(32)));
test('signing is deterministic', () => sign([1, 2], SK2) === sign([1, 2], SK2) && sign([1, 2], SK2) !== sign([1, 2], SK));
test('a bad secret key is an error', () => { try { sign('a', 'abc'); return false; } catch { return true; } });

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
