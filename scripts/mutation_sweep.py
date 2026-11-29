"""Mutation sweep: for each Python brick, a few one-token changes (a comparison, a boolean, a
return value, an off-by-one) are made to its code, one at a time, and the brick's own tests run;
a change they do not notice "survives". A survivor is behaviour no test of that brick looks at:
read it, then either test it or see why the change means nothing (some do). The Lean checks
(scripts/*_diff.py) look at more than the bricks' own tests, so a survivor may still be caught
there.

    python3 -B scripts/mutation_sweep.py [seed] [changes per brick]

Bytecode is not written (-B): a change and its undoing can land in the same second with the same
size, and Python would then load the changed code from its cache (29 Nov 2026, the first run).
Results go to mutation_sweep.json in the current directory. Added 29 Nov 2026."""
import ast, glob, io, json, os, random, shutil, subprocess, sys, tokenize
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'implementations', 'python')
OUT = 'mutation_sweep.json'
SWAPS = [(' < ', ' <= '), (' <= ', ' < '), (' > ', ' >= '), (' >= ', ' > '), (' == ', ' != '), (' != ', ' == '),
         (' and ', ' or '), (' or ', ' and '), ('return True', 'return False'), ('return False', 'return True'),
         (' + 1', ' - 1'), (' - 1', ' + 1'), ('if not ', 'if ')]
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
per = int(sys.argv[2]) if len(sys.argv) > 2 else 6
results = []
for init in sorted(glob.glob(ROOT + '/level-*/*/__init__.py')):
    d = os.path.dirname(init)
    if not glob.glob(d + '/test_*.py'):
        continue
    src = open(init).read()
    lines = src.split('\n')
    # the lines of docstrings (a string standing alone as a statement) are not code
    in_string = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
            in_string.update(range(node.lineno - 1, node.end_lineno or node.lineno))
    # where a comment starts on a line: a change after it means nothing
    comment_at = {}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT:
            comment_at[tok.start[0] - 1] = tok.start[1]
    cands = []
    for i, l in enumerate(lines):
        s = l.strip()
        if i in in_string:
            continue
        if s.startswith(('#', '"""', "'''")) or not s or s.startswith(('def ', 'class ', 'import ', 'from ')):
            continue
        code = l[:comment_at.get(i, len(l))]
        for a, b in SWAPS:
            if a in code and code.count('"') % 2 == 0:
                cands.append((i, a, b))
    rng.shuffle(cands)
    tried = 0
    for i, a, b in cands:
        if tried >= per:
            break
        new = lines[:]
        new[i] = lines[i].replace(a, b, 1)
        text = '\n'.join(new)
        try:
            ast.parse(text)
        except SyntaxError:
            continue
        tried += 1
        shutil.copy(init, init + '.keep')
        try:
            open(init, 'w').write(text)
            r = subprocess.run([sys.executable, '-B', '-m', 'pytest', '-q', '-x', '-p', 'no:cacheprovider', '--import-mode=importlib', '.'],
                               cwd=d, capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1'))
            killed = r.returncode != 0
        except subprocess.TimeoutExpired:
            killed = True
        finally:
            shutil.copy(init + '.keep', init); os.remove(init + '.keep')
        results.append({'brick': d.replace(ROOT + '/', ''), 'line': i + 1, 'from': a.strip(), 'to': b.strip(),
                        'code': lines[i].strip()[:140], 'killed': killed})
json.dump(results, open(OUT, 'w'), indent=1)
k = sum(r['killed'] for r in results)
print(f'{k} of {len(results)} killed; {len(results) - k} survived')
