#!/usr/bin/env python3
"""Make the files of a release in a new folder: the wheel, NOTES.md and SHA256SUMS. It publishes nothing.

    python3 scripts/release.py 0.2.0rc1 FOLDER

It refuses when the version is not that of the package or of a wheel that a page names, when something in the
tree is not committed, and when scripts/test_all.sh does not pass or leaves a group out (SKIP). A piece that says
NOT RUN, because this machine cannot run it, is named in the notes.
"""
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_python_package as package  # noqa: E402

NOTES = """# uncode {version}

Made on {day} from commit {commit}. {kind}

    sha256sum --check SHA256SUMS
    python3 -m venv ~/uncode && ~/uncode/bin/pip install ./{wheel}
    ~/uncode/bin/uncode demo

It holds one command, `uncode`: a broker that keeps an agent's tools and passwords, so that the agent can only ask,
a person's yes or no signed with a key, a log of both, and a checker of that log. The Python bricks of levels 0 to 5
come with it. It needs Python 3.11 or newer and nothing else; the broker needs Linux.

`OPERATE.md` in the repository says how to run it on a server, and so does the copy that `uncode setup` puts at
`/opt/uncode/_tree/OPERATE.md`. `broker/README.md` says what it does not do. The rules are proved in Lean on models;
the code is tested, not proved.

## Tests on this commit

`scripts/test_all.sh` passed: {groups}.
{left_out}"""


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True, stdout=subprocess.PIPE, text=True).stdout


def clean_commit():
    """The commit the tree stands at, with nothing beside it."""
    changed = git("status", "--porcelain")
    if changed:
        sys.exit(f"refused: the tree is not clean:\n{changed}")
    return git("rev-parse", "HEAD").strip()


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    version, folder = argv[0], os.path.abspath(argv[1])
    if version != package.VERSION:
        sys.exit(f"refused: scripts/build_python_package.py makes {package.VERSION}, not {version}")
    for page in git("ls-files", "*.md").splitlines():
        with open(os.path.join(ROOT, page), encoding="utf-8") as fh:
            for named in re.findall(r"uncode-([^\s/<>]+)-py3-none-any\.whl", fh.read()):
                if named != version:
                    sys.exit(f"refused: {page} names the wheel of {named}, not of {version}")
    if os.path.lexists(folder):
        sys.exit(f"refused: {folder} exists")
    commit = clean_commit()
    print("running scripts/test_all.sh, which takes some minutes", flush=True)
    tests = subprocess.run(["bash", os.path.join(ROOT, "scripts", "test_all.sh")], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
                           env={k: v for k, v in os.environ.items() if k != "UNCODE_ALLOW_ALONE"})
    left_out = re.findall(r"^SKIP  .*", tests.stdout, re.M)
    if tests.returncode or left_out:
        print(tests.stdout[-6000:])
        sys.exit("refused: scripts/test_all.sh " + ("left out: " + "; ".join(left_out) if left_out else "did not pass"))
    if clean_commit() != commit:
        sys.exit("refused: the tree moved to another commit while the tests ran")
    not_run = sorted(set(re.findall(r"^.*NOT RUN.*", tests.stdout, re.M)))
    wheel = package.build()[1]
    os.makedirs(folder)
    shutil.copy(wheel, folder)
    with open(os.path.join(folder, "NOTES.md"), "w", encoding="utf-8") as fh:
        fh.write(NOTES.format(version=version, commit=commit, wheel=os.path.basename(wheel), day=datetime.date.today().strftime("%d %b %Y"),
                              kind="It is a candidate: try it before you rely on it." if re.search("[a-z]", version) else "",
                              groups=", ".join(re.findall(r"^PASS  (\S+)$", tests.stdout, re.M)),
                              left_out="".join(f"\nNot run on the machine that made this: {line}\n" for line in not_run)))
    names = sorted(os.listdir(folder))
    with open(os.path.join(folder, "SHA256SUMS"), "w", encoding="utf-8") as fh:
        for name in names:
            with open(os.path.join(folder, name), "rb") as made:
                fh.write(f"{hashlib.sha256(made.read()).hexdigest()}  {name}\n")
    print(f"{folder}: {', '.join(names)}, SHA256SUMS. Nothing was published.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
