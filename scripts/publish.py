#!/usr/bin/env python3
"""
uncode.it Publish Pipeline
---------------------------
Prepares locked primitives for distribution across TypeScript, Python, and Go.

Does NOT actually publish (no npm publish, pip upload, etc.).
Generates all packaging artifacts so a separate credentialed step can publish.

Usage:
  python3 publish.py prepare --lang typescript
  python3 publish.py prepare --all
  python3 publish.py verify
  python3 publish.py dry-run --lang python
"""

import argparse
import json
import logging
import os
import sys
from pathlib import Path

# ── Constants ────────────────────────────────────────────────────────────────

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()
SPECS_DIR = REPO / "specs"
IMPL_DIR = REPO / "implementations"
SCORES_PATH = REPO / "council-scores" / "scores.json"
STATE_PATH = REPO / "factory_state.json"

LEVELS = {
    0: ["identity", "constant", "converge", "hash", "compose", "apply", "partial", "flip",
        "curry", "noop", "not", "and", "or", "equals", "compare",
        "clone", "is-type", "pair", "nothing"],
    1: ["if-then", "pipe", "guard", "select", "loop", "retry", "timeout",
        "filter", "map", "reduce", "merge", "split", "tap", "fallback",
        "race", "join", "memo", "debounce", "throttle", "defer", "try-catch"],
    2: ["option", "result", "list", "iterator", "validator", "transformer",
        "matcher", "fetcher", "stream", "emitter", "circuit-breaker",
        "scheduler", "pool", "lens", "batch"],
    3: ["api-client", "cache", "middleware", "monitor", "pipeline", "queue",
        "router", "state-machine", "store", "worker"],
    4: ["api-gateway", "auth-system", "bug-detector", "data-pipeline",
        "event-bus", "notification-system", "task-engine"],
    5: ["web-service", "cli-tool", "agent"],
    6: ["factory", "council", "evolver"],
    7: ["federation", "registry", "genesis"],
    8: ["observer", "discoverer", "governor"],
    9: ["synthesizer", "philosopher", "transcender"],
    10: ["mirror", "empathy", "narrative"],
}

LANGUAGES = ["typescript", "python", "go", "reasoning"]

GO_MODULE_BASE = "github.com/jmartinmatias/uncode.it/implementations/go"

# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("publish")

# ── Helpers ──────────────────────────────────────────────────────────────────

def snake(name: str) -> str:
    """Convert kebab-case to snake_case."""
    return name.replace("-", "_")


def _load_council_scores() -> dict:
    """Load council scores from scores.json."""
    if SCORES_PATH.exists():
        try:
            return json.loads(SCORES_PATH.read_text())
        except (json.JSONDecodeError, KeyError):
            log.warning("Could not parse %s", SCORES_PATH)
    return {}


def _load_factory_state() -> dict:
    """Load factory_state.json if it exists."""
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text())
        except (json.JSONDecodeError, KeyError):
            log.warning("Could not parse %s", STATE_PATH)
    return {}


def is_locked(level: int, primitive: str, lang: str = "") -> bool:
    """
    Determine if a primitive is locked (approved for publishing).

    Checks in order:
    1. factory_state.json — explicit lock status
    2. council-scores/scores.json — verdict == PASS with avg >= 4.5
    3. locked/ directory — if implementation exists there

    If none of these exist, the primitive is NOT locked.
    """
    # Check factory_state.json
    state = _load_factory_state()
    locked_list = state.get("locked", [])
    if isinstance(locked_list, list):
        for entry in locked_list:
            if isinstance(entry, dict):
                if entry.get("level") == level and entry.get("primitive") == primitive:
                    return True
            elif isinstance(entry, str):
                if entry == primitive or entry == f"L{level}/{primitive}":
                    return True

    # Check council scores
    scores = _load_council_scores()
    results = scores.get("results", {})
    # Look for any language verdict
    search_langs = [lang] if lang else LANGUAGES
    for search_lang in search_langs:
        key = f"{search_lang}/L{level}/{primitive}"
        result = results.get(key)
        if result and result.get("verdict") == "PASS":
            avg = result.get("avg", 0)
            if avg and avg >= 4.5:
                return True

    # Check locked/ directory
    locked_dir = REPO / "locked" / f"level-{level}" / primitive
    if locked_dir.exists():
        return True

    return False


def find_locked_primitives(lang: str = "") -> list[dict]:
    """Find all locked primitives, optionally filtered by language."""
    locked = []
    for level, primitives in sorted(LEVELS.items()):
        for prim in primitives:
            if is_locked(level, prim, lang):
                locked.append({"level": level, "primitive": prim})
    return locked


def impl_exists(lang: str, level: int, primitive: str) -> bool:
    """Check if an implementation exists for a given lang/level/primitive."""
    base = IMPL_DIR / lang / f"level-{level}" / primitive
    if not base.exists():
        return False
    if lang == "typescript":
        return any(base.glob("*.ts"))
    elif lang == "python":
        return any(base.glob("*.py"))
    elif lang == "go":
        return any(base.glob("*.go"))
    return False


# ── TypeScript Publishing ────────────────────────────────────────────────────

def _ts_package_json(level: int, primitive: str, patch: int = 1) -> dict:
    """Generate package.json for a TypeScript primitive."""
    return {
        "name": f"@uncode/{primitive}",
        "version": f"0.{level}.{patch}",
        "description": f"uncode.it Level {level} primitive: {primitive}",
        "main": "dist/index.js",
        "types": "dist/index.d.ts",
        "type": "module",
        "scripts": {
            "build": "tsc",
            "test": "vitest run",
            "prepublishOnly": "npm run build",
        },
        "files": ["dist/", "README.md"],
        "keywords": ["uncode", "primitives", f"level-{level}", primitive],
        "author": "uncode.it",
        "license": "MIT",
        "repository": {
            "type": "git",
            "url": "https://github.com/jmartinmatias/uncode.it.git",
            "directory": f"implementations/typescript/level-{level}/{primitive}",
        },
        "devDependencies": {
            "typescript": "^5.9.0",
        },
    }


def _ts_tsconfig(level: int, primitive: str) -> dict:
    """Generate tsconfig.json for a primitive package."""
    return {
        "compilerOptions": {
            "target": "ES2022",
            "module": "ESNext",
            "moduleResolution": "bundler",
            "declaration": True,
            "declarationMap": True,
            "sourceMap": True,
            "outDir": "./dist",
            "rootDir": ".",
            "strict": True,
            "esModuleInterop": True,
            "skipLibCheck": True,
            "forceConsistentCasingInFileNames": True,
        },
        "include": ["*.ts"],
        "exclude": ["*.test.ts", "*.spec.ts", "dist"],
    }


def prepare_typescript(locked: list[dict], dry_run: bool = False) -> list[str]:
    """Generate TypeScript publishing artifacts for locked primitives."""
    actions = []

    for entry in locked:
        level, prim = entry["level"], entry["primitive"]
        prim_dir = IMPL_DIR / "typescript" / f"level-{level}" / prim

        if not impl_exists("typescript", level, prim):
            log.warning("No TS implementation for %s (L%d), skipping", prim, level)
            continue

        # package.json
        pkg_path = prim_dir / "package.json"
        pkg_data = _ts_package_json(level, prim)

        # If existing package.json, preserve patch version
        if pkg_path.exists():
            try:
                existing = json.loads(pkg_path.read_text())
                existing_version = existing.get("version", "")
                parts = existing_version.split(".")
                if len(parts) == 3:
                    pkg_data["version"] = f"0.{level}.{int(parts[2]) + 1}"
            except (json.JSONDecodeError, ValueError):
                pass

        if dry_run:
            actions.append(f"[DRY-RUN] Would write {pkg_path}")
            actions.append(f"  package: {pkg_data['name']}@{pkg_data['version']}")
        else:
            pkg_path.write_text(json.dumps(pkg_data, indent=2) + "\n")
            actions.append(f"Wrote {pkg_path}")

        # tsconfig.json
        tsconfig_path = prim_dir / "tsconfig.json"
        tsconfig_data = _ts_tsconfig(level, prim)
        if dry_run:
            actions.append(f"[DRY-RUN] Would write {tsconfig_path}")
        else:
            tsconfig_path.write_text(json.dumps(tsconfig_data, indent=2) + "\n")
            actions.append(f"Wrote {tsconfig_path}")

    # Generate barrel index.ts
    barrel_path = IMPL_DIR / "typescript" / "index.ts"
    barrel_lines = [
        "// Auto-generated barrel file — re-exports all locked primitives",
        "// Generated by publish.py",
        "",
    ]
    for entry in locked:
        level, prim = entry["level"], entry["primitive"]
        if impl_exists("typescript", level, prim):
            # Determine export name (camelCase)
            export_name = snake(prim).replace("_", "")
            # Use * to re-export everything
            rel_path = f"./level-{level}/{prim}/index.js"
            barrel_lines.append(
                f"export * as {snake(prim)} from './level-{level}/{prim}/index.js';"
            )

    barrel_content = "\n".join(barrel_lines) + "\n"
    if dry_run:
        actions.append(f"[DRY-RUN] Would write {barrel_path}")
        actions.append(f"  {len(locked)} re-exports")
    else:
        barrel_path.parent.mkdir(parents=True, exist_ok=True)
        barrel_path.write_text(barrel_content)
        actions.append(f"Wrote {barrel_path}")

    return actions


# ── Python Publishing ────────────────────────────────────────────────────────

def _pyproject_toml(locked: list[dict]) -> str:
    """Generate pyproject.toml for unified uncode package."""
    # Determine version from highest locked level
    max_level = max((e["level"] for e in locked), default=0)
    prim_count = len(locked)

    return f'''[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "uncode"
version = "0.{max_level}.{prim_count}"
description = "Universal code primitives — strip code down to its essence"
readme = "README.md"
license = {{text = "MIT"}}
requires-python = ">=3.10"
classifiers = [
    "Development Status :: 3 - Alpha",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Topic :: Software Development :: Libraries",
    "Typing :: Typed",
]
keywords = ["primitives", "functional", "composable", "uncode"]

[project.urls]
Homepage = "https://github.com/jmartinmatias/uncode.it"
Repository = "https://github.com/jmartinmatias/uncode.it"

[tool.setuptools.packages.find]
where = ["."]
include = ["uncode*"]

[tool.setuptools.package-data]
uncode = ["py.typed"]

[tool.pytest.ini_options]
testpaths = ["uncode"]
python_files = ["test_*.py", "*_test.py"]
'''


def prepare_python(locked: list[dict], dry_run: bool = False) -> list[str]:
    """Generate Python publishing artifacts for locked primitives."""
    actions = []
    py_dir = IMPL_DIR / "python"

    # Generate pyproject.toml
    pyproject_path = py_dir / "pyproject.toml"
    pyproject_content = _pyproject_toml(locked)
    if dry_run:
        actions.append(f"[DRY-RUN] Would write {pyproject_path}")
    else:
        py_dir.mkdir(parents=True, exist_ok=True)
        pyproject_path.write_text(pyproject_content)
        actions.append(f"Wrote {pyproject_path}")

    # Generate uncode/ package structure with __init__.py files
    # Top-level uncode/__init__.py
    uncode_pkg = py_dir / "uncode"
    top_init_lines = [
        '"""uncode — Universal code primitives."""',
        "",
    ]

    levels_with_prims: dict[int, list[str]] = {}
    for entry in locked:
        level, prim = entry["level"], entry["primitive"]
        if impl_exists("python", level, prim):
            levels_with_prims.setdefault(level, []).append(prim)

    for level in sorted(levels_with_prims.keys()):
        top_init_lines.append(f"from uncode import level{level}")

    top_init_content = "\n".join(top_init_lines) + "\n"
    top_init_path = uncode_pkg / "__init__.py"
    if dry_run:
        actions.append(f"[DRY-RUN] Would write {top_init_path}")
    else:
        uncode_pkg.mkdir(parents=True, exist_ok=True)
        top_init_path.write_text(top_init_content)
        actions.append(f"Wrote {top_init_path}")

    # py.typed marker for PEP 561
    py_typed_path = uncode_pkg / "py.typed"
    if dry_run:
        actions.append(f"[DRY-RUN] Would write {py_typed_path}")
    else:
        py_typed_path.write_text("")
        actions.append(f"Wrote {py_typed_path}")

    # Per-level __init__.py
    for level, prims in sorted(levels_with_prims.items()):
        level_pkg = uncode_pkg / f"level{level}"
        level_init_lines = [
            f'"""Level {level} primitives."""',
            "",
        ]

        for prim in sorted(prims):
            mod_name = snake(prim)
            # Create symlink or import reference to actual implementation
            level_init_lines.append(
                f"from uncode.level{level} import {mod_name}"
            )

        level_init_path = level_pkg / "__init__.py"
        if dry_run:
            actions.append(f"[DRY-RUN] Would write {level_init_path}")
        else:
            level_pkg.mkdir(parents=True, exist_ok=True)
            level_init_path.write_text("\n".join(level_init_lines) + "\n")
            actions.append(f"Wrote {level_init_path}")

        # Per-primitive module __init__.py that imports from the implementation
        for prim in sorted(prims):
            mod_name = snake(prim)
            prim_pkg = level_pkg / mod_name
            prim_init_path = prim_pkg / "__init__.py"

            # Path from uncode/level{N}/{prim}/ to implementations/python/level-{N}/{prim}/
            impl_rel = (
                IMPL_DIR / "python" / f"level-{level}" / prim / "__init__.py"
            )
            if not impl_rel.exists():
                log.warning(
                    "No __init__.py for Python %s (L%d), skipping module",
                    prim, level,
                )
                continue

            prim_init_content = (
                f'"""Level {level} primitive: {prim}."""\n'
                f"import importlib\n"
                f"import sys\n"
                f"from pathlib import Path\n\n"
                f"# Import from the actual implementation\n"
                f'_impl_path = Path(__file__).parent.parent.parent.parent / "level-{level}" / "{prim}"\n'
                f"sys.path.insert(0, str(_impl_path))\n"
                f"from {mod_name} import *  # noqa: F401,F403\n"
                f"sys.path.pop(0)\n"
            )

            if dry_run:
                actions.append(f"[DRY-RUN] Would write {prim_init_path}")
            else:
                prim_pkg.mkdir(parents=True, exist_ok=True)
                prim_init_path.write_text(prim_init_content)
                actions.append(f"Wrote {prim_init_path}")

    return actions


# ── Go Publishing ────────────────────────────────────────────────────────────

def prepare_go(locked: list[dict], dry_run: bool = False) -> list[str]:
    """Generate Go publishing artifacts for locked primitives."""
    actions = []
    go_dir = IMPL_DIR / "go"

    workspace_members = []

    for entry in locked:
        level, prim = entry["level"], entry["primitive"]
        prim_dir = go_dir / f"level-{level}" / prim

        if not impl_exists("go", level, prim):
            log.warning("No Go implementation for %s (L%d), skipping", prim, level)
            continue

        go_mod_path = prim_dir / "go.mod"
        expected_module = f"{GO_MODULE_BASE}/level-{level}/{prim}"
        rel_path = f"level-{level}/{prim}"
        workspace_members.append(f"./{rel_path}")

        # Check go.mod exists and is correct
        if go_mod_path.exists():
            content = go_mod_path.read_text()
            if f"module {expected_module}" not in content:
                # Existing go.mod has wrong module path — check actual path
                actual_module = ""
                for line in content.splitlines():
                    if line.startswith("module "):
                        actual_module = line.split("module ", 1)[1].strip()
                        break
                if actual_module != expected_module:
                    log.warning(
                        "Go module path mismatch for %s: expected %s, got %s",
                        prim, expected_module, actual_module,
                    )
                    if not dry_run:
                        # Fix the module path
                        fixed = content.replace(
                            f"module {actual_module}",
                            f"module {expected_module}",
                        )
                        go_mod_path.write_text(fixed)
                        actions.append(f"Fixed module path in {go_mod_path}")
                    else:
                        actions.append(
                            f"[DRY-RUN] Would fix module path in {go_mod_path}"
                        )
            else:
                actions.append(f"Verified {go_mod_path}")
        else:
            # Generate go.mod
            go_mod_content = (
                f"module {expected_module}\n\ngo 1.22\n"
            )
            if dry_run:
                actions.append(f"[DRY-RUN] Would write {go_mod_path}")
            else:
                prim_dir.mkdir(parents=True, exist_ok=True)
                go_mod_path.write_text(go_mod_content)
                actions.append(f"Wrote {go_mod_path}")

    # Generate go.work at implementations/go/
    if workspace_members:
        go_work_path = go_dir / "go.work"
        go_work_lines = [
            "go 1.22",
            "",
            "use (",
        ]
        for member in sorted(workspace_members):
            go_work_lines.append(f"\t{member}")
        go_work_lines.append(")")
        go_work_lines.append("")
        go_work_content = "\n".join(go_work_lines)

        if dry_run:
            actions.append(f"[DRY-RUN] Would write {go_work_path}")
            actions.append(f"  {len(workspace_members)} workspace members")
        else:
            go_work_path.write_text(go_work_content)
            actions.append(f"Wrote {go_work_path}")

    return actions


# ── Commands ─────────────────────────────────────────────────────────────────

PREPARE_DISPATCH = {
    "typescript": prepare_typescript,
    "python": prepare_python,
    "go": prepare_go,
}


def cmd_prepare(args):
    """Generate publishing artifacts for locked primitives."""
    if args.all:
        langs = LANGUAGES
    elif args.lang:
        if args.lang not in LANGUAGES:
            log.error("Unknown language: %s. Choose from: %s", args.lang, LANGUAGES)
            sys.exit(1)
        langs = [args.lang]
    else:
        log.error("Specify --lang <language> or --all")
        sys.exit(1)

    locked = find_locked_primitives()
    if not locked:
        log.warning(
            "No locked primitives found. Check council-scores/scores.json "
            "or factory_state.json for lock status."
        )
        print("\nNo locked primitives to publish.")
        print("A primitive is locked when:")
        print("  - factory_state.json lists it as locked, OR")
        print("  - council scores show verdict=PASS with avg >= 4.5, OR")
        print("  - it exists in the locked/ directory")
        return

    log.info("Found %d locked primitives", len(locked))
    for entry in locked:
        log.info("  L%d/%s", entry["level"], entry["primitive"])

    total_actions = []
    for lang in langs:
        log.info("Preparing %s artifacts...", lang)
        prepare_fn = PREPARE_DISPATCH[lang]
        actions = prepare_fn(locked, dry_run=False)
        total_actions.extend(actions)
        for action in actions:
            print(f"  {action}")

    print(f"\nDone: {len(total_actions)} actions for {len(langs)} language(s)")


def cmd_verify(args):
    """Verify that all locked primitives have publishing configs."""
    locked = find_locked_primitives()
    if not locked:
        print("No locked primitives found.")
        return

    issues = []
    ok_count = 0

    print(f"\nVerifying {len(locked)} locked primitives...\n")
    print(f"{'Primitive':<22} {'TS pkg.json':<14} {'PY impl':<12} {'GO go.mod':<12}")
    print(f"{'-' * 22} {'-' * 14} {'-' * 12} {'-' * 12}")

    for entry in locked:
        level, prim = entry["level"], entry["primitive"]
        label = f"L{level}/{prim}"

        # TypeScript
        ts_pkg = IMPL_DIR / "typescript" / f"level-{level}" / prim / "package.json"
        ts_ok = ts_pkg.exists()

        # Python
        py_init = IMPL_DIR / "python" / f"level-{level}" / prim / "__init__.py"
        py_ok = py_init.exists()

        # Go
        go_mod = IMPL_DIR / "go" / f"level-{level}" / prim / "go.mod"
        go_ok = go_mod.exists()

        ts_status = "OK" if ts_ok else "MISSING"
        py_status = "OK" if py_ok else "MISSING"
        go_status = "OK" if go_ok else "MISSING"

        print(f"  {label:<20} {ts_status:<14} {py_status:<12} {go_status:<12}")

        if not ts_ok:
            issues.append(f"{label}: missing TypeScript package.json")
        if not py_ok:
            issues.append(f"{label}: missing Python __init__.py")
        if not go_ok:
            issues.append(f"{label}: missing Go go.mod")

        if ts_ok and py_ok and go_ok:
            ok_count += 1

    print(f"\n{ok_count}/{len(locked)} primitives fully configured")
    if issues:
        print(f"\nIssues ({len(issues)}):")
        for issue in issues:
            print(f"  - {issue}")
        print("\nRun 'publish.py prepare --all' to generate missing artifacts.")
    else:
        print("\nAll locked primitives are ready for publishing.")


def cmd_dry_run(args):
    """Show what would be published without making changes."""
    if args.lang:
        if args.lang not in LANGUAGES:
            log.error("Unknown language: %s. Choose from: %s", args.lang, LANGUAGES)
            sys.exit(1)
        langs = [args.lang]
    else:
        langs = LANGUAGES

    locked = find_locked_primitives()
    if not locked:
        print("No locked primitives found. Nothing to publish.")
        return

    print(f"\n{'=' * 60}")
    print(f"DRY RUN — {len(locked)} locked primitives")
    print(f"{'=' * 60}\n")

    for entry in locked:
        print(f"  L{entry['level']}/{entry['primitive']}")
    print()

    for lang in langs:
        print(f"--- {lang.upper()} ---")
        prepare_fn = PREPARE_DISPATCH[lang]
        actions = prepare_fn(locked, dry_run=True)
        for action in actions:
            print(f"  {action}")
        print()


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="uncode.it Publish Pipeline — prepare locked primitives for distribution",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 publish.py prepare --lang typescript
  python3 publish.py prepare --all
  python3 publish.py verify
  python3 publish.py dry-run --lang python
        """,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # prepare
    prep_parser = subparsers.add_parser(
        "prepare", help="Generate publishing artifacts for locked primitives"
    )
    prep_parser.add_argument(
        "--lang", type=str, choices=LANGUAGES, help="Target language"
    )
    prep_parser.add_argument(
        "--all", action="store_true", help="Prepare all languages"
    )

    # verify
    subparsers.add_parser(
        "verify", help="Check that all locked primitives have publish configs"
    )

    # dry-run
    dry_parser = subparsers.add_parser(
        "dry-run", help="Show what would be published without changes"
    )
    dry_parser.add_argument(
        "--lang", type=str, choices=LANGUAGES, help="Target language (default: all)"
    )

    args = parser.parse_args()

    if args.command == "prepare":
        cmd_prepare(args)
    elif args.command == "verify":
        cmd_verify(args)
    elif args.command == "dry-run":
        cmd_dry_run(args)


if __name__ == "__main__":
    main()
