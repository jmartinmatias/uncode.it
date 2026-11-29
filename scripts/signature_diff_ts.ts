// TypeScript level 1 signature verify on the cases of scripts/signature_diff.py.
import { readFileSync } from 'node:fs';
import { verify } from '../implementations/typescript/level-1/signature/index';

const cases = JSON.parse(readFileSync(0, 'utf8')) as { value: unknown; sig: string; pub: string }[];
process.stdout.write(JSON.stringify(cases.map((c) => verify(c.value, c.sig, c.pub))));
