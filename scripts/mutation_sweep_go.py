"""Mutation sweep for the Go bricks, as scripts/mutation_sweep.py does for Python: one-token changes to
each brick's source, one at a time, and the brick's own tests run (go test); a change they do not
notice survives. Comments are skipped, and a change that does not compile is not counted. Added 29
Nov 2026.

    python3 scripts/mutation_sweep_go.py [seed] [changes per brick]

Results go to mutation_sweep_go.json in the current directory."""
import glob, json, os, random, shutil, subprocess, sys

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'implementations', 'go')
SWAPS = [(' < ', ' <= '), (' <= ', ' < '), (' > ', ' >= '), (' >= ', ' > '), (' == ', ' != '), (' != ', ' == '),
         (' && ', ' || '), (' || ', ' && '), ('return true', 'return false'), ('return false', 'return true'),
         (' + 1', ' - 1'), (' - 1', ' + 1'), ('if !', 'if ')]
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
for mod in sorted(glob.glob(ROOT + '/level-*/*/go.mod')):
    d = os.path.dirname(mod)
    srcs = [f for f in glob.glob(d + '/*.go') if not f.endswith('_test.go')]
    if not glob.glob(d + '/*_test.go'):
        continue
    cands = []
    for src_path in srcs:
        lines = open(src_path).read().split('\n')
        in_block = False
        for i, l in enumerate(lines):
            code, in_block = code_part(l, in_block)
            if code.count('"') % 2 or code.count('`'):
                continue
            for a, b in SWAPS:
                if a in code:
                    cands.append((src_path, i, a, b))
    rng.shuffle(cands)
    done = 0
    for src_path, i, a, b in cands:
        if done >= per:
            break
        lines = open(src_path).read().split('\n')
        new = lines[:]
        new[i] = lines[i].replace(a, b, 1)
        shutil.copy(src_path, src_path + '.keep')
        try:
            open(src_path, 'w').write('\n'.join(new))
            if subprocess.run(['go', 'vet', '.'], cwd=d, capture_output=True, text=True, timeout=300).returncode != 0:
                continue  # does not compile (or vet refuses it): not a mutant
            done += 1
            try:
                r = subprocess.run(['go', 'test', '-count=1', '.'], cwd=d, capture_output=True, text=True, timeout=180)
                killed = r.returncode != 0
            except subprocess.TimeoutExpired:
                killed = True
        finally:
            shutil.copy(src_path + '.keep', src_path); os.remove(src_path + '.keep')
        results.append({'brick': os.path.relpath(src_path, ROOT), 'line': i + 1, 'from': a.strip(), 'to': b.strip(),
                        'code': lines[i].strip()[:140], 'killed': killed})
        print(('killed  ' if killed else 'SURVIVES'), results[-1]['brick'], i + 1, a.strip(), '->', b.strip(), flush=True)
json.dump(results, open('mutation_sweep_go.json', 'w'), indent=1)
k = sum(r['killed'] for r in results)
print(f'{k} of {len(results)} killed; {len(results) - k} survived')
