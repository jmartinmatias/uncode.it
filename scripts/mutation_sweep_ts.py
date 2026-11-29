"""Mutation sweep for the TypeScript bricks, as scripts/mutation_sweep.py does for Python: one-token
changes to each brick's source, one at a time, and the brick's own test file run (npx tsx); a change
it does not notice survives. Comments are skipped. Added 29 Nov 2026.

    python3 scripts/mutation_sweep_ts.py [seed] [changes per brick]

Results go to mutation_sweep_ts.json in the current directory."""
import glob, json, os, random, shutil, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'implementations', 'typescript')
SWAPS = [(' < ', ' <= '), (' <= ', ' < '), (' > ', ' >= '), (' >= ', ' > '), (' === ', ' !== '), (' !== ', ' === '),
         (' && ', ' || '), (' || ', ' && '), ('return true', 'return false'), ('return false', 'return true'),
         (' + 1', ' - 1'), (' - 1', ' + 1'), ('if (!', 'if (')]
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
per = int(sys.argv[2]) if len(sys.argv) > 2 else 5


def code_part(line, in_block):
    """The part of the line that is code: no // comment, no /* */ block. Strings are left as they are."""
    out, i = '', 0
    while i < len(line):
        if in_block:
            j = line.find('*/', i)
            if j < 0:
                return out, True
            in_block, i = False, j + 2
            continue
        if line.startswith('/*', i):
            in_block, i = True, i + 2
            continue
        if line.startswith('//', i):
            break
        out += line[i]; i += 1
    return out, in_block


results = []
for test in sorted(glob.glob(ROOT + '/level-*/*/*.test.ts')):
    d = os.path.dirname(test)
    srcs = [f for f in glob.glob(d + '/*.ts') if not f.endswith('.test.ts') and not f.endswith('scenarios.test.ts')]
    srcs = [f for f in srcs if os.path.getsize(f) > 300] or srcs  # index.ts re-exports are skipped when there is more
    for src_path in srcs:
        lines = open(src_path).read().split('\n')
        cands, in_block = [], False
        for i, l in enumerate(lines):
            code, in_block = code_part(l, in_block)
            if code.strip().startswith(('*', 'import ', 'export type', 'type ', 'interface ')):
                continue
            for a, b in SWAPS:
                if a in code and code.count("'") % 2 == 0 and code.count('`') % 2 == 0:
                    cands.append((i, a, b))
        rng.shuffle(cands)
        for i, a, b in cands[:per]:
            new = lines[:]
            new[i] = lines[i].replace(a, b, 1)
            shutil.copy(src_path, src_path + '.keep')
            try:
                open(src_path, 'w').write('\n'.join(new))
                tests = [t for t in glob.glob(d + '/*.test.ts')]
                killed = False
                for t in tests:
                    r = subprocess.run(['npx', 'tsx', t], capture_output=True, text=True, timeout=120)
                    if r.returncode != 0:
                        killed = True
                        break
            except subprocess.TimeoutExpired:
                killed = True
            finally:
                shutil.copy(src_path + '.keep', src_path); os.remove(src_path + '.keep')
            results.append({'brick': os.path.relpath(src_path, ROOT), 'line': i + 1, 'from': a.strip(), 'to': b.strip(),
                            'code': lines[i].strip()[:140], 'killed': killed})
json.dump(results, open('mutation_sweep_ts.json', 'w'), indent=1)
k = sum(r['killed'] for r in results)
print(f'{k} of {len(results)} killed; {len(results) - k} survived')
