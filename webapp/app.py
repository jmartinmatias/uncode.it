"""uncode.it — Interactive Web Explorer

A full-featured web application to explore, visualize, and interact with
the uncode.it universal primitive system.

Run:
    pip install flask markdown anthropic
    python webapp/app.py
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any

import markdown
import urllib.request
import urllib.error
from flask import Flask, render_template, request, jsonify, abort, Response, stream_with_context, redirect, send_from_directory

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
SPECS = ROOT / "specs"
BREWING_UI_DIST = ROOT / "brewing" / "ui" / "dist"
IMPL = ROOT / "implementations"
SCORES_FILE = ROOT / "council-scores" / "scores.json"
REASONING = IMPL / "reasoning"
EXAMPLES = ROOT / "examples" / "reasoning-recipes"
SAVED_RECIPES = ROOT / "examples" / "reasoning-recipes"

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Factory sessions DB (SQLite)
# ---------------------------------------------------------------------------

FACTORY_DB = ROOT / "webapp" / "factory_sessions.db"


def get_db():
    """Get a SQLite connection (creates tables on first call)."""
    db = sqlite3.connect(str(FACTORY_DB))
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        created_at TEXT DEFAULT (datetime('now')),
        prompt TEXT,
        spec TEXT,
        scenarios TEXT,
        implementation TEXT,
        tests TEXT,
        scenario_results TEXT,
        council_scores TEXT,
        verdict TEXT,
        avg_score REAL,
        min_threshold REAL,
        model TEXT,
        status TEXT DEFAULT 'created'
    )""")
    db.commit()
    return db


# ---------------------------------------------------------------------------
# Level metadata
# ---------------------------------------------------------------------------

LEVEL_META: dict[int, dict[str, str]] = {
    0: {"name": "Axioms", "desc": "Irreducible atoms — everything composes from here"},
    1: {"name": "Molecules", "desc": "Single-purpose compositions of axioms"},
    2: {"name": "Proteins", "desc": "Functional building blocks — data types & patterns"},
    3: {"name": "Cells", "desc": "Standalone services — state, routing, caching"},
    4: {"name": "Organs", "desc": "Multi-cell systems — gateways, pipelines, auth"},
    5: {"name": "Organisms", "desc": "Complete applications — web service, CLI, agent"},
    6: {"name": "Factory", "desc": "The self-building layer — factory, council, evolver"},
    7: {"name": "Ecosystem", "desc": "Multi-factory coordination — federation, registry"},
    8: {"name": "Intelligence", "desc": "Meta-cognitive — observer, discoverer, governor"},
    9: {"name": "Transcendence", "desc": "Philosopher, synthesizer, transcender"},
    10: {"name": "Emergence", "desc": "Empathy, mirror, narrative"},
}

LANGUAGES = ["python", "typescript", "go", "reasoning"]
LANG_LABELS = {
    "python": "Python",
    "typescript": "TypeScript",
    "go": "Go",
    "reasoning": "Reasoning",
}

# ---------------------------------------------------------------------------
# Search index (cached in memory — #6)
# ---------------------------------------------------------------------------

_search_index: list[dict] | None = None


def build_search_index() -> list[dict]:
    """Build and cache a search index of all primitives + spec text."""
    global _search_index
    if _search_index is not None:
        return _search_index

    index = []
    for lvl in range(11):
        for name in list_primitives(lvl):
            spec = read_spec(lvl, name)
            index.append({
                "level": lvl,
                "name": name,
                "text": (name + " " + (spec or "")).lower(),
            })
    _search_index = index
    return index


# ---------------------------------------------------------------------------
# Data loaders
# ---------------------------------------------------------------------------


def load_scores() -> dict[str, Any]:
    """Load council scores from JSON."""
    if SCORES_FILE.exists():
        return json.loads(SCORES_FILE.read_text())
    return {}


def list_primitives(level: int) -> list[str]:
    """Return sorted primitive names for a level from specs."""
    level_dir = SPECS / f"level-{level}"
    if not level_dir.is_dir():
        return []
    return sorted(
        d.name
        for d in level_dir.iterdir()
        if d.is_dir() and not d.name.startswith(".")
    )


def read_spec(level: int, name: str) -> str | None:
    """Read SPEC.md for a primitive."""
    path = SPECS / f"level-{level}" / name / "SPEC.md"
    if path.exists():
        return path.read_text()
    return None


def read_implementation(lang: str, level: int, name: str) -> str | None:
    """Read the main implementation file."""
    base = IMPL / lang / f"level-{level}" / name
    if not base.is_dir():
        base = IMPL / lang / f"level-{level}" / name.replace("-", "_")
    if not base.is_dir():
        return None

    candidates = {
        "python": ["__init__.py"],
        "typescript": ["index.ts"],
        "go": [f"{name}.go", f"{name.replace('-', '_')}.go"],
        "reasoning": ["pattern.md"],
    }
    for filename in candidates.get(lang, []):
        f = base / filename
        if f.exists():
            return f.read_text()
    for f in sorted(base.iterdir()):
        if f.is_file() and not f.name.startswith(".") and f.suffix in (
            ".py", ".ts", ".go", ".md"
        ):
            return f.read_text()
    return None


def read_reasoning_pattern(level: int, name: str) -> str | None:
    """Read a reasoning pattern markdown file."""
    return read_implementation("reasoning", level, name)


def extract_usage_snippets(code: str) -> list[str]:
    """Extract usage examples from docstrings (lines with >>>)."""
    snippets = []
    current: list[str] = []
    in_example = False
    for line in code.split("\n"):
        stripped = line.strip()
        if stripped.startswith(">>>"):
            in_example = True
            current.append(stripped[4:] if stripped.startswith(">>> ") else stripped[3:])
        elif in_example and stripped.startswith("..."):
            current.append(stripped[4:] if stripped.startswith("... ") else stripped[3:])
        elif in_example and stripped and not stripped.startswith("#"):
            # Result line
            current.append(f"# => {stripped}")
            snippets.append("\n".join(current))
            current = []
            in_example = False
        elif in_example:
            if current:
                snippets.append("\n".join(current))
                current = []
            in_example = False
    if current:
        snippets.append("\n".join(current))
    return snippets


def load_recipes() -> list[dict[str, str]]:
    """Load reasoning recipe examples."""
    recipes = []
    if EXAMPLES.is_dir():
        for f in sorted(EXAMPLES.iterdir()):
            if f.suffix == ".md" and f.name != "README.md":
                content = f.read_text()
                title = content.split("\n")[0].lstrip("# ").strip()
                recipes.append({
                    "slug": f.stem,
                    "title": title,
                    "content": content,
                })
    return recipes


def get_scores_for_primitive(
    scores: dict, level: int, name: str
) -> dict[str, dict]:
    """Get council scores across all languages for a primitive."""
    result = {}
    lang_prefixes = {"python": "py", "typescript": "ts", "go": "go", "reasoning": "reasoning"}
    for lang, prefix in lang_prefixes.items():
        key = f"{prefix}/L{level}/{name}"
        if key in scores:
            result[lang] = scores[key]
    return result


def compute_dashboard_stats(scores: dict) -> dict[str, Any]:
    """Compute aggregate statistics for the dashboard."""
    total = len(scores)
    passed = sum(1 for s in scores.values() if s.get("verdict") == "PASS")

    by_lang: dict[str, list[float]] = {}
    by_level: dict[str, list[float]] = {}
    by_dimension: dict[str, list[float]] = {
        "correctness": [], "performance": [], "security": [],
        "elegance": [], "composability": [],
    }

    for key, data in scores.items():
        parts = key.split("/")
        if len(parts) < 3:
            continue
        lang, level = parts[0], parts[1]
        final = data.get("final", data.get("initial", {}))

        by_lang.setdefault(lang, []).append(data.get("avg", 0))
        by_level.setdefault(level, []).append(data.get("avg", 0))
        for dim in by_dimension:
            if dim in final:
                by_dimension[dim].append(final[dim])

    def avg(lst: list[float]) -> float:
        return round(sum(lst) / len(lst), 2) if lst else 0

    return {
        "total": total,
        "passed": passed,
        "pass_rate": round(passed / total * 100, 1) if total else 0,
        "overall_avg": avg([s.get("avg", 0) for s in scores.values()]),
        "by_lang": {k: avg(v) for k, v in sorted(by_lang.items())},
        "by_level": {k: avg(v) for k, v in sorted(by_level.items())},
        "by_dimension": {k: avg(v) for k, v in by_dimension.items()},
    }


# ---------------------------------------------------------------------------
# Template helpers
# ---------------------------------------------------------------------------


def md(text: str) -> str:
    """Convert markdown to HTML."""
    return markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "codehilite", "toc"],
    )


app.jinja_env.globals["md"] = md
app.jinja_env.globals["LEVEL_META"] = LEVEL_META
app.jinja_env.globals["LANG_LABELS"] = LANG_LABELS

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def home():
    return redirect("/brewing")


@app.route("/explore")
def explore():
    levels = []
    for lvl in range(11):
        prims = list_primitives(lvl)
        if prims:
            levels.append({"level": lvl, "meta": LEVEL_META.get(lvl, {}), "primitives": prims})
    return render_template("explore.html", levels=levels)


@app.route("/primitive/<int:level>/<name>")
def primitive_detail(level: int, name: str):
    spec = read_spec(level, name)
    if spec is None:
        abort(404)

    scores = load_scores()
    prim_scores = get_scores_for_primitive(scores, level, name)

    implementations = {}
    for lang in LANGUAGES:
        code = read_implementation(lang, level, name)
        if code:
            implementations[lang] = code

    # Extract usage snippets from Python implementation docstrings
    usage_snippets = []
    py_code = implementations.get("python", "")
    if py_code:
        usage_snippets = extract_usage_snippets(py_code)

    return render_template(
        "primitive.html",
        level=level,
        name=name,
        meta=LEVEL_META.get(level, {}),
        spec=spec,
        implementations=implementations,
        scores=prim_scores,
        usage_snippets=usage_snippets,
        code_languages=[l for l in ["python", "typescript", "go"] if l in implementations],
        siblings=[p for p in list_primitives(level) if p != name],
    )


@app.route("/council")
def council_dashboard():
    scores = load_scores()
    stats = compute_dashboard_stats(scores)

    primitives_table = []
    for key, data in sorted(scores.items()):
        parts = key.split("/")
        if len(parts) < 3:
            continue
        lang, level_str, pname = parts[0], parts[1], "/".join(parts[2:])
        final = data.get("final", data.get("initial", {}))
        primitives_table.append({
            "key": key,
            "lang": lang,
            "level": level_str,
            "name": pname,
            "correctness": final.get("correctness", 0),
            "performance": final.get("performance", 0),
            "security": final.get("security", 0),
            "elegance": final.get("elegance", 0),
            "composability": final.get("composability", 0),
            "avg": data.get("avg", 0),
            "verdict": data.get("verdict", "?"),
            "rounds": data.get("rounds", 1),
        })

    return render_template(
        "council.html", stats=stats, primitives=primitives_table
    )


@app.route("/reasoning")
def reasoning():
    recipes = load_recipes()

    patterns = []
    for lvl in range(11):
        level_dir = REASONING / f"level-{lvl}"
        if not level_dir.is_dir():
            continue
        for d in sorted(level_dir.iterdir()):
            if d.is_dir():
                pat = read_reasoning_pattern(lvl, d.name)
                if pat:
                    title = pat.split("\n")[0].lstrip("# ").strip()
                    patterns.append({
                        "level": lvl,
                        "name": d.name,
                        "title": title,
                        "content": pat,
                    })

    return render_template("reasoning.html", patterns=patterns, recipes=recipes)


@app.route("/reasoning/recipe/<slug>")
def reasoning_recipe(slug: str):
    recipes = load_recipes()
    recipe = next((r for r in recipes if r["slug"] == slug), None)
    if recipe is None:
        abort(404)
    return render_template("recipe.html", recipe=recipe)


@app.route("/composition")
def composition():
    """Composition map showing how primitives build on each other."""
    return render_template("composition.html", LEVEL_META=LEVEL_META)


# ---------------------------------------------------------------------------
# Generator — AI-powered reasoning recipe builder (Ollama + Claude)
# ---------------------------------------------------------------------------

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")


def load_reasoning_catalog() -> str:
    """Build a compact catalog of all reasoning patterns for the LLM prompt."""
    lines = []
    for lvl in range(11):
        level_dir = REASONING / f"level-{lvl}"
        if not level_dir.is_dir():
            continue
        for d in sorted(level_dir.iterdir()):
            if not d.is_dir():
                continue
            pat = read_reasoning_pattern(lvl, d.name)
            if pat:
                parts = pat.split("\n\n", 2)
                summary = parts[1].strip() if len(parts) > 1 else ""
                lines.append(f"- **{d.name}** (L{lvl}): {summary}")
    return "\n".join(lines)


def load_example_recipes() -> str:
    """Load existing recipes as few-shot examples."""
    recipes = load_recipes()
    if not recipes:
        return ""
    return recipes[0]["content"]


GENERATOR_SYSTEM = """\
You are the uncode.it reasoning recipe generator. You compose structured \
thinking recipes from universal reasoning primitives.

Given a user's decision or question, you produce a step-by-step reasoning \
recipe that chains together the right primitives — exactly like the examples below.

## Rules
1. Each step uses ONE reasoning primitive and explains how to apply it to THIS specific decision.
2. Show the composed pipeline as `pipe(step1, step2, ...)` at the end.
3. Use markdown formatting with ## for steps, tables where useful, code blocks for the pipe.
4. Include actionable checklists, scoring rubrics, or concrete questions — not abstract advice.
5. The recipe should be 6-10 steps. Pick the primitives that genuinely fit; don't force all of them.
6. Start with the recipe title as an H1, then `> Solved with pipe(...)` as a subtitle.
7. End with a "Composed Result" section showing the full pipe() and a one-line summary.
8. Add `*Built with [uncode.it](https://github.com/jmartinmatias/uncode.it) reasoning patterns.*` at the very end.
"""


def build_user_message(prompt: str) -> str:
    catalog = load_reasoning_catalog()
    example = load_example_recipes()
    return f"""\
## Available Reasoning Primitives
{catalog}

## Example Recipe
{example}

---

## User's Question
{prompt}

Generate a reasoning recipe for this decision. Follow the exact format of the example above."""


def ollama_list_models() -> list[dict]:
    """Fetch available models from Ollama."""
    try:
        req = urllib.request.Request(f"{OLLAMA_URL}/api/tags")
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read())
            return [
                {
                    "id": m["name"],
                    "name": m["name"],
                    "provider": "ollama",
                    "size": m.get("size", 0),
                }
                for m in data.get("models", [])
            ]
    except (urllib.error.URLError, OSError):
        return []


def claude_list_models() -> list[dict]:
    """Return available Claude models if API key is set."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return []
    return [
        {"id": "claude-sonnet-4-20250514", "name": "Claude Sonnet 4", "provider": "anthropic"},
        {"id": "claude-haiku-4-5-20251001", "name": "Claude Haiku 4.5", "provider": "anthropic"},
    ]


def stream_ollama(model: str, prompt: str):
    """Stream a response from Ollama's chat API."""
    user_message = build_user_message(prompt)
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": GENERATOR_SYSTEM},
            {"role": "user", "content": user_message},
        ],
        "stream": True,
    }).encode()

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
    )

    yield f"data: {json.dumps({'status': 'loading'})}\n\n"

    with urllib.request.urlopen(req, timeout=600) as resp:
        first_token = True
        for line in resp:
            if not line.strip():
                continue
            chunk = json.loads(line)
            msg = chunk.get("message", {})

            if first_token:
                first_token = False
                yield f"data: {json.dumps({'status': 'generating'})}\n\n"

            thinking = msg.get("thinking", "")
            if thinking:
                yield f"data: {json.dumps({'think': thinking})}\n\n"

            text = msg.get("content", "")
            if text:
                yield f"data: {json.dumps({'text': text})}\n\n"

            if chunk.get("done"):
                break

    yield "data: {\"done\": true}\n\n"


def stream_claude(model: str, prompt: str):
    """Stream a response from the Anthropic API."""
    import anthropic
    api_key = os.environ["ANTHROPIC_API_KEY"]
    client = anthropic.Anthropic(api_key=api_key)
    user_message = build_user_message(prompt)

    with client.messages.stream(
        model=model,
        max_tokens=4096,
        system=GENERATOR_SYSTEM,
        messages=[{"role": "user", "content": user_message}],
    ) as response:
        for text in response.text_stream:
            yield f"data: {json.dumps({'text': text})}\n\n"
    yield "data: {\"done\": true}\n\n"


@app.route("/generate")
def generate_page():
    return render_template("generate.html")


@app.route("/api/models")
def api_models():
    """Return all available models (Ollama local + Claude cloud)."""
    models = ollama_list_models() + claude_list_models()
    return jsonify(models)


@app.route("/api/generate", methods=["POST"])
def api_generate():
    """Stream a generated reasoning recipe from the chosen model."""
    data = request.get_json()
    prompt = (data or {}).get("prompt", "").strip()
    model = (data or {}).get("model", "").strip()
    provider = (data or {}).get("provider", "ollama").strip()

    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400
    if not model:
        return jsonify({"error": "No model selected"}), 400

    if provider == "anthropic":
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not api_key:
            return jsonify({
                "error": "ANTHROPIC_API_KEY not set. Export it before running the app."
            }), 500
        streamer = stream_claude(model, prompt)
    else:
        streamer = stream_ollama(model, prompt)

    return Response(
        stream_with_context(streamer),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Save recipe (#1)
# ---------------------------------------------------------------------------


@app.route("/api/save-recipe", methods=["POST"])
def api_save_recipe():
    """Save a generated recipe as a markdown file."""
    data = request.get_json()
    content = (data or {}).get("content", "").strip()
    if not content:
        return jsonify({"error": "No content to save"}), 400

    # Extract title from first line
    first_line = content.split("\n")[0].lstrip("# ").strip()
    # Slugify the title
    slug = re.sub(r"[^a-z0-9]+", "-", first_line.lower()).strip("-")[:60]
    if not slug:
        slug = f"recipe-{int(time.time())}"

    # Avoid overwriting
    path = SAVED_RECIPES / f"{slug}.md"
    counter = 2
    while path.exists():
        path = SAVED_RECIPES / f"{slug}-{counter}.md"
        counter += 1

    SAVED_RECIPES.mkdir(parents=True, exist_ok=True)
    path.write_text(content)

    return jsonify({"slug": path.stem, "path": str(path)})


@app.route("/api/export-pdf", methods=["POST"])
def api_export_pdf():
    """Export markdown content as a styled HTML page suitable for print-to-PDF."""
    if request.is_json:
        data = request.get_json()
        content = (data or {}).get("content", "").strip()
        title = (data or {}).get("title", "Recipe").strip()
    else:
        content = request.form.get("content", "").strip()
        title = request.form.get("title", "Recipe").strip()
    if not content:
        return jsonify({"error": "No content"}), 400

    html_body = md(content)
    html = f"""<!DOCTYPE html>
<html><head>
<meta charset="utf-8">
<title>{title} — uncode.it</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 700px; margin: 40px auto; padding: 0 20px; color: #1a1a2e; line-height: 1.7; }}
h1 {{ font-size: 28px; margin-bottom: 4px; }}
h2 {{ font-size: 20px; margin-top: 28px; border-bottom: 1px solid #ddd; padding-bottom: 4px; }}
h3 {{ font-size: 16px; }}
code {{ background: #f0f0f4; padding: 2px 6px; border-radius: 3px; font-family: 'SF Mono', monospace; font-size: 13px; }}
pre {{ background: #f0f0f4; padding: 16px; border-radius: 8px; overflow-x: auto; }}
pre code {{ background: none; padding: 0; }}
blockquote {{ border-left: 3px solid #6366f1; padding-left: 16px; color: #555; }}
table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; }}
th {{ background: #f0f0f4; }}
.footer {{ margin-top: 40px; padding-top: 16px; border-top: 1px solid #ddd; font-size: 12px; color: #888; text-align: center; }}
@media print {{ body {{ margin: 0; }} .no-print {{ display: none; }} }}
</style>
</head><body>
{html_body}
<div class="footer">Generated with uncode.it reasoning patterns</div>
<script class="no-print">window.print();</script>
</body></html>"""

    return Response(html, mimetype="text/html")


# ---------------------------------------------------------------------------
# API endpoints (for interactive features)
# ---------------------------------------------------------------------------


@app.route("/api/scores")
def api_scores():
    scores = load_scores()
    lang = request.args.get("lang")
    level = request.args.get("level")

    if lang or level:
        filtered = {}
        for key, data in scores.items():
            parts = key.split("/")
            if len(parts) < 3:
                continue
            if lang and parts[0] != lang:
                continue
            if level and parts[1] != level:
                continue
            filtered[key] = data
        return jsonify(filtered)
    return jsonify(scores)


@app.route("/api/primitives/<int:level>")
def api_primitives(level: int):
    prims = list_primitives(level)
    return jsonify(prims)


@app.route("/api/search")
def api_search():
    """Search primitives using the in-memory index (#6)."""
    q = request.args.get("q", "").lower().strip()
    if not q:
        return jsonify([])

    index = build_search_index()
    results = []
    for entry in index:
        if q in entry["name"]:
            results.append({"level": entry["level"], "name": entry["name"], "match": "name"})
        elif q in entry["text"]:
            results.append({"level": entry["level"], "name": entry["name"], "match": "spec"})
    return jsonify(results[:20])


# ---------------------------------------------------------------------------
# Composition tree & shareable recipes
# ---------------------------------------------------------------------------

# Full compositions map (mirrors the JS one in composition.html)
COMPOSITIONS: dict[str, list[str]] = {
    "if-then": ["compose", "not", "and", "or"], "select": ["if-then"],
    "guard": ["and", "equals"], "loop": ["if-then", "apply"],
    "pipe": ["compose"], "try-catch": ["apply"], "fallback": ["try-catch"],
    "map": ["apply"], "filter": ["apply", "not"], "reduce": ["apply"],
    "merge": ["apply"], "tap": ["apply", "noop"], "memo": ["memoize", "equals"],
    "retry": ["try-catch", "loop"], "timeout": ["race"],
    "debounce": ["defer"], "throttle": ["defer"], "defer": ["apply"],
    "race": ["apply"], "split": ["apply"], "join": ["reduce"],
    "option": ["nothing", "map", "fallback"], "result": ["try-catch", "map"],
    "list": ["pair", "nothing", "map", "filter", "reduce"],
    "iterator": ["map", "filter", "reduce"],
    "stream": ["map", "filter", "split", "join"],
    "validator": ["guard", "reduce", "result"],
    "transformer": ["map", "filter", "reduce", "pipe"],
    "fetcher": ["retry", "timeout", "fallback"],
    "matcher": ["select", "guard"], "emitter": ["map", "filter"],
    "circuit-breaker": ["if-then", "timeout", "retry"],
    "pool": ["reduce", "defer", "race"], "batch": ["reduce", "map", "split"],
    "scheduler": ["defer", "reduce", "loop"], "lens": ["compose", "pair"],
    "api-client": ["fetcher", "result", "circuit-breaker", "transformer"],
    "worker": ["stream", "result", "emitter", "circuit-breaker"],
    "pipeline": ["transformer", "result", "emitter", "validator"],
    "state-machine": ["matcher", "result", "emitter", "validator"],
    "store": ["lens", "emitter", "option", "stream"],
    "cache": ["option", "result", "scheduler", "emitter"],
    "queue": ["list", "scheduler", "result", "emitter"],
    "router": ["matcher", "result", "validator", "transformer"],
    "middleware": ["transformer", "result", "validator", "emitter"],
    "monitor": ["stream", "validator", "emitter", "circuit-breaker"],
    "api-gateway": ["router", "middleware", "cache", "monitor", "state-machine"],
    "auth-system": ["store", "middleware", "cache", "api-client", "state-machine"],
    "notification-system": ["router", "queue", "cache", "worker", "store"],
    "data-pipeline": ["pipeline", "queue", "worker", "monitor", "cache"],
    "event-bus": ["queue", "router", "store", "worker", "monitor"],
    "task-engine": ["state-machine", "pipeline", "queue", "worker", "store", "monitor"],
    "web-service": ["api-gateway", "auth-system", "data-pipeline", "event-bus", "task-engine", "notification-system"],
    "cli-tool": ["router", "task-engine", "data-pipeline", "notification-system"],
    "agent": ["task-engine", "event-bus", "data-pipeline", "api-gateway", "notification-system"],
    "factory": ["agent", "cli-tool", "web-service", "task-engine", "event-bus", "data-pipeline", "notification-system"],
    "council": ["agent", "task-engine", "event-bus", "pipeline"],
    "evolver": ["factory", "agent", "task-engine", "data-pipeline", "store"],
    "federation": ["factory", "agent", "event-bus", "task-engine"],
    "registry": ["web-service", "data-pipeline", "store", "cache", "matcher"],
    "genesis": ["factory", "council", "evolver", "agent", "task-engine"],
    "observer": ["registry", "council", "data-pipeline", "event-bus", "monitor"],
    "discoverer": ["genesis", "registry", "factory", "council", "agent"],
    "governor": ["federation", "evolver", "council", "agent"],
    "philosopher": ["governor", "observer", "genesis", "evolver"],
    "synthesizer": ["observer", "discoverer", "registry", "council"],
    "transcender": ["discoverer", "genesis", "federation", "factory"],
    "empathy": ["transcender", "observer", "discoverer"],
    "mirror": ["philosopher", "observer", "governor"],
    "narrative": ["philosopher", "synthesizer", "governor"],
}


def build_dep_tree(name: str, visited: set | None = None) -> dict:
    """Recursively build a full dependency tree down to L0 axioms."""
    if visited is None:
        visited = set()
    if name in visited:
        return {"name": name, "circular": True}
    visited = visited | {name}
    deps = COMPOSITIONS.get(name, [])
    children = [build_dep_tree(d, visited) for d in deps]
    return {"name": name, "children": children}


def build_enables_tree(name: str, visited: set | None = None) -> dict:
    """Build upward tree: what does this primitive enable?"""
    if visited is None:
        visited = set()
    if name in visited:
        return {"name": name, "circular": True}
    visited = visited | {name}
    used_by = [k for k, v in COMPOSITIONS.items() if name in v]
    children = [build_enables_tree(u, visited) for u in sorted(used_by)]
    return {"name": name, "children": children}


@app.route("/api/dep-tree/<name>")
def api_dep_tree(name: str):
    """Full recursive dependency tree for a primitive."""
    return jsonify(build_dep_tree(name))


@app.route("/api/enables-tree/<name>")
def api_enables_tree(name: str):
    """Full recursive 'what can I build' tree for a primitive."""
    return jsonify(build_enables_tree(name))


@app.route("/r/<short_id>")
def short_recipe(short_id: str):
    """Shareable short URL for recipes."""
    recipes = load_recipes()
    # Match by first 8 chars of hash of slug
    for r in recipes:
        h = hashlib.sha256(r["slug"].encode()).hexdigest()[:8]
        if h == short_id:
            return render_template("recipe.html", recipe=r)
    abort(404)


@app.route("/api/recipe-url/<slug>")
def api_recipe_url(slug: str):
    """Get the shareable short URL for a recipe."""
    h = hashlib.sha256(slug.encode()).hexdigest()[:8]
    return jsonify({"short_url": f"/r/{h}", "slug": slug})


@app.route("/tools")
def tools_index():
    """Developer tools built from uncode.it primitives."""
    return render_template("tools.html")


@app.route("/tools/debugger")
def tools_debugger():
    """Pipeline debugger — trace data through composed functions."""
    return render_template("tools_debugger.html")


@app.route("/tools/resilience")
def tools_resilience():
    """Resilience tester — test retry/timeout/circuit-breaker against URLs."""
    return render_template("tools_resilience.html")


@app.route("/tools/builder")
def tools_builder():
    """API client builder — compose primitives into working code."""
    return render_template("tools_builder.html")


@app.route("/api/test-url", methods=["POST"])
def api_test_url():
    """Hit a URL with configured resilience settings and return results."""
    data = request.get_json() or {}
    url = data.get("url", "").strip()
    retries = min(int(data.get("retries", 3)), 10)
    timeout_ms = min(int(data.get("timeout", 5000)), 30000)
    breaker_threshold = min(int(data.get("breaker", 3)), 10)

    if not url:
        return jsonify({"error": "URL required"}), 400

    results = []
    failures = 0
    breaker_open = False

    for attempt in range(1, retries + 1):
        if breaker_open:
            results.append({
                "attempt": attempt,
                "status": "circuit_open",
                "message": f"Circuit breaker open after {breaker_threshold} failures",
                "duration_ms": 0,
            })
            continue

        start = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "uncode.it-resilience-tester/1.0"})
            with urllib.request.urlopen(req, timeout=timeout_ms / 1000) as resp:
                duration = round((time.time() - start) * 1000)
                body_preview = resp.read(500).decode("utf-8", errors="replace")
                results.append({
                    "attempt": attempt,
                    "status": "success",
                    "http_status": resp.status,
                    "duration_ms": duration,
                    "body_preview": body_preview[:200],
                })
                failures = 0  # Reset on success
        except Exception as e:
            duration = round((time.time() - start) * 1000)
            failures += 1
            timed_out = duration >= timeout_ms * 0.9
            results.append({
                "attempt": attempt,
                "status": "timeout" if timed_out else "error",
                "message": str(e)[:200],
                "duration_ms": duration,
            })
            if failures >= breaker_threshold:
                breaker_open = True

    return jsonify({
        "url": url,
        "results": results,
        "total_attempts": len(results),
        "breaker_opened": breaker_open,
    })


@app.route("/tools/factory")
def tools_factory():
    """The Dark Factory — spec in, working software out."""
    return render_template("tools_factory.html")


@app.route("/api/factory/spec", methods=["POST"])
def api_factory_spec():
    """Generate a spec + holdout scenarios from a plain-language prompt."""
    data = request.get_json() or {}
    prompt = data.get("prompt", "").strip()
    model = data.get("model", "").strip()
    provider = data.get("provider", "ollama").strip()

    if not prompt:
        return jsonify({"error": "Prompt is required"}), 400
    if not model:
        return jsonify({"error": "No model selected"}), 400

    # Load reasoning catalog for context on available primitives
    catalog = load_reasoning_catalog()

    spec_system = """\
You are the uncode.it Dark Factory Architect. Given a plain-language description \
of what someone needs, you produce two things:

1. A formal SPECIFICATION in markdown (## Name, ### Purpose, ### Interface, ### Behavior)
2. HOLDOUT SCENARIOS — behavioral tests the builder will never see

You know the uncode.it primitive hierarchy. When relevant, identify which \
existing primitives the new module should compose from (e.g., "composes: \
retry + timeout + circuit-breaker"). Use the uncode.it spec format.

## Output Format
Return EXACTLY two sections separated by `---SCENARIOS---`:

```
## module-name

### Purpose
...

### Interface
...

### Behavior
...

### Composes
...

---SCENARIOS---

1. Scenario one description
2. Scenario two description
...
```

Write 6-10 holdout scenarios that cover happy path, edge cases, and error handling. \
These scenarios must test BEHAVIOR from the outside — not implementation details."""

    user_msg = f"""## Available uncode.it Primitives
{catalog}

## User's Request
{prompt}

Generate a formal spec and holdout scenarios for this."""

    def stream():
        full_text = ""
        try:
            if provider == "anthropic":
                import anthropic
                client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
                with client.messages.stream(
                    model=model, max_tokens=4096, system=spec_system,
                    messages=[{"role": "user", "content": user_msg}],
                ) as response:
                    for text in response.text_stream:
                        full_text += text
                        yield f"data: {json.dumps({'text': text})}\n\n"
            else:
                payload = json.dumps({
                    "model": model,
                    "messages": [
                        {"role": "system", "content": spec_system},
                        {"role": "user", "content": user_msg},
                    ],
                    "stream": True,
                }).encode()
                req = urllib.request.Request(
                    f"{OLLAMA_URL}/api/chat", data=payload,
                    headers={"Content-Type": "application/json"},
                )
                yield f"data: {json.dumps({'status': 'loading'})}\n\n"
                with urllib.request.urlopen(req, timeout=600) as resp:
                    for line in resp:
                        if not line.strip():
                            continue
                        chunk = json.loads(line)
                        msg = chunk.get("message", {})
                        thinking = msg.get("thinking", "")
                        if thinking:
                            yield f"data: {json.dumps({'think': thinking})}\n\n"
                        text = msg.get("content", "")
                        if text:
                            full_text += text
                            yield f"data: {json.dumps({'text': text})}\n\n"
                        if chunk.get("done"):
                            break

            # Split spec and scenarios
            if "---SCENARIOS---" in full_text:
                parts = full_text.split("---SCENARIOS---", 1)
                spec = parts[0].strip()
                scenarios = parts[1].strip()
            else:
                spec = full_text.strip()
                scenarios = ""

            yield f"data: {json.dumps({'done': True, 'spec': spec, 'scenarios': scenarios})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return Response(
        stream_with_context(stream()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/factory/run", methods=["POST"])
def api_factory_run():
    """Run the full dark factory pipeline: spec → build → test → evaluate."""
    data = request.get_json() or {}
    spec_text = data.get("spec", "").strip()
    model = data.get("model", "").strip()
    provider = data.get("provider", "ollama").strip()
    scenarios = data.get("scenarios", "").strip()
    min_threshold = float(data.get("min_threshold", 4.0))
    session_id = data.get("session_id", hashlib.sha256(f"{time.time()}".encode()).hexdigest()[:12])
    prompt_text = data.get("prompt", "").strip()

    if not spec_text:
        return jsonify({"error": "Specification is required"}), 400
    if not model:
        return jsonify({"error": "No model selected"}), 400

    factory_system = """\
You are the uncode.it Dark Factory — an autonomous software builder.

You receive a specification and produce:
1. Working Python implementation
2. Test scenarios that verify correctness

## Rules
- Write clean, production-quality Python code
- Include type hints, docstrings, and `__all__` exports
- The code must be self-contained (no external deps beyond stdlib)
- After the implementation, write pytest test functions that cover:
  - Happy path
  - Edge cases
  - Error handling
- DO NOT see or reference the holdout scenarios — they test you separately

## Output Format
Return EXACTLY two fenced code blocks:
1. ```python\\n# implementation\\n...\\n```
2. ```python\\n# tests\\n...\\n```

Nothing else. No explanation. Just the two code blocks.
"""

    council_system = """\
You are one of 5 council agents evaluating code quality.
Score the implementation on this dimension: {dimension}

## Scoring (use decimals — e.g. 4.2, 3.75, 4.93)
5.0 = Exceptional, nothing to improve
4.5-4.9 = Excellent, very minor suggestions
4.0-4.4 = Strong, minor improvements possible
3.5-3.9 = Good but has notable gaps
3.0-3.4 = Adequate, needs work
2.0-2.9 = Below standard, significant issues
1.0-1.9 = Fails basic requirements

## Required Output
Return a JSON object with these exact fields:
{{
  "score": <float between 1.0 and 5.0>,
  "feedback": "<2-3 sentence detailed assessment>",
  "strengths": ["<strength 1>", "<strength 2>"],
  "improvements": ["<improvement 1>", "<improvement 2>"]
}}
"""

    dimensions = ["correctness", "performance", "security", "elegance", "composability"]

    def _call_llm(system: str, user_msg: str, stream_phase: str | None = None):
        """Helper to call LLM (streaming or non-streaming)."""
        full = ""
        if provider == "anthropic":
            import anthropic
            client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
            if stream_phase:
                with client.messages.stream(
                    model=model, max_tokens=4096, system=system,
                    messages=[{"role": "user", "content": user_msg}],
                ) as response:
                    for text in response.text_stream:
                        full += text
                        yield f"data: {json.dumps({'phase': stream_phase, 'text': text})}\n\n"
            else:
                msg = client.messages.create(
                    model=model, max_tokens=2048, system=system,
                    messages=[{"role": "user", "content": user_msg}],
                )
                full = msg.content[0].text
        else:
            payload = json.dumps({
                "model": model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_msg},
                ],
                "stream": bool(stream_phase),
            }).encode()
            req = urllib.request.Request(
                f"{OLLAMA_URL}/api/chat", data=payload,
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=600) as resp:
                if stream_phase:
                    for line in resp:
                        if not line.strip():
                            continue
                        chunk = json.loads(line)
                        msg = chunk.get("message", {})
                        thinking = msg.get("thinking", "")
                        if thinking:
                            yield f"data: {json.dumps({'phase': stream_phase, 'think': thinking})}\n\n"
                        text = msg.get("content", "")
                        if text:
                            full += text
                            yield f"data: {json.dumps({'phase': stream_phase, 'text': text})}\n\n"
                        if chunk.get("done"):
                            break
                else:
                    chunk = json.loads(resp.read())
                    full = chunk.get("message", {}).get("content", "")
        # Store result in a mutable container the caller can access
        _call_llm._result = full

    def stream():
        import re as _re

        # ── Phase 1: BUILD ──────────────────────────────────────
        yield f"data: {json.dumps({'phase': 'build', 'status': 'Building implementation from spec...', 'session_id': session_id})}\n\n"

        build_prompt = f"## Specification\n{spec_text}\n\nBuild the implementation and tests now."
        impl_text = ""
        try:
            for chunk in _call_llm(factory_system, build_prompt, stream_phase="build"):
                yield chunk
            impl_text = _call_llm._result
        except Exception as e:
            yield f"data: {json.dumps({'phase': 'build', 'error': str(e)})}\n\n"
            yield "data: {\"done\": true}\n\n"
            return

        code_blocks = _re.findall(r'```python\n(.*?)```', impl_text, _re.DOTALL)
        implementation = code_blocks[0].strip() if code_blocks else ""
        tests = code_blocks[1].strip() if len(code_blocks) > 1 else ""

        yield f"data: {json.dumps({'phase': 'build_done', 'implementation': implementation, 'tests': tests})}\n\n"

        # ── Phase 2: TEST (holdout scenarios — GATE) ────────────
        yield f"data: {json.dumps({'phase': 'test', 'status': 'Running holdout scenarios...'})}\n\n"

        scenario_results = []
        if scenarios:
            test_prompt = f"""Here is a Python implementation:

```python
{implementation}
```

Here are holdout behavioral scenarios it must satisfy. The builder never saw these.
For each scenario, state PASS or FAIL with a detailed explanation.

## Holdout Scenarios
{scenarios}

Return a JSON array: [{{"scenario": "description", "verdict": "PASS|FAIL", "reason": "detailed explanation"}}]"""

            try:
                for chunk in _call_llm(
                    "You evaluate code against behavioral scenarios. Return only valid JSON.",
                    test_prompt
                ):
                    pass  # non-streaming
                test_result = _call_llm._result

                json_match = _re.search(r'\[.*\]', test_result, _re.DOTALL)
                if json_match:
                    scenario_results = json.loads(json_match.group())
                else:
                    scenario_results = [{"scenario": "parse error", "verdict": "UNKNOWN", "reason": test_result[:200]}]
            except Exception as e:
                scenario_results = [{"scenario": "error", "verdict": "ERROR", "reason": str(e)[:200]}]

        yield f"data: {json.dumps({'phase': 'test_done', 'scenarios': scenario_results})}\n\n"

        # ── GATE: All scenarios must pass before council ────────
        failed_scenarios = [s for s in scenario_results if s.get("verdict") != "PASS"]
        max_fix_attempts = 3
        fix_attempt = 0

        while failed_scenarios and fix_attempt < max_fix_attempts:
            fix_attempt += 1
            n_failed = len(failed_scenarios)
            n_total = len(scenario_results)
            n_passed = n_total - n_failed

            yield f"data: {json.dumps({'phase': 'holdout_fixing', 'attempt': fix_attempt, 'max_attempts': max_fix_attempts, 'failed': n_failed, 'passed': n_passed, 'total': n_total, 'status': f'Auto-fixing {n_failed} failed scenario(s) (attempt {fix_attempt}/{max_fix_attempts})...'})}\n\n"

            # Build failure feedback for the LLM
            failure_details = []
            for s in failed_scenarios:
                failure_details.append(f"SCENARIO: {s.get('scenario', '?')}\nVERDICT: FAIL\nREASON: {s.get('reason', 'unknown')}")
            failure_text = "\n\n".join(failure_details)

            fix_system = """\
You are the uncode.it Dark Factory Fixer. You receive a Python implementation \
that failed holdout scenarios. Fix the code so ALL scenarios pass.

Rules:
- Fix ONLY the issues described in the failure feedback
- Do NOT break any currently passing scenarios
- Return ONLY the fixed Python code — no markdown fences, no explanations
- Keep the same public API (function names, class names, parameters)
- Keep type hints, docstrings, and __all__ exports"""

            fix_user = f"""## Current implementation (has {n_failed} failing scenarios)
```python
{implementation}
```

## Specification
{spec_text}

## Failed holdout scenarios with reasons
{failure_text}

Fix the implementation so ALL scenarios pass. Return ONLY the fixed code."""

            yield f"data: {json.dumps({'phase': 'holdout_fixing', 'status': f'Generating fix for {n_failed} failed scenario(s)...'})}\n\n"

            fixed_impl = ""
            try:
                if provider == "anthropic":
                    import anthropic
                    fix_client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
                    with fix_client.messages.stream(
                        model=model, max_tokens=4096, system=fix_system,
                        messages=[{"role": "user", "content": fix_user}],
                    ) as response:
                        for text in response.text_stream:
                            fixed_impl += text
                            yield f"data: {json.dumps({'phase': 'holdout_fix_stream', 'text': text})}\n\n"
                else:
                    payload = json.dumps({
                        "model": model,
                        "messages": [
                            {"role": "system", "content": fix_system},
                            {"role": "user", "content": fix_user},
                        ],
                        "stream": True,
                    }).encode()
                    req = urllib.request.Request(
                        f"{OLLAMA_URL}/api/chat", data=payload,
                        headers={"Content-Type": "application/json"},
                    )
                    with urllib.request.urlopen(req, timeout=600) as resp:
                        for api_line in resp:
                            if not api_line.strip():
                                continue
                            chunk = json.loads(api_line)
                            msg = chunk.get("message", {})
                            text = msg.get("content", "")
                            if text:
                                fixed_impl += text
                                yield f"data: {json.dumps({'phase': 'holdout_fix_stream', 'text': text})}\n\n"
                            if chunk.get("done"):
                                break
            except Exception as e:
                yield f"data: {json.dumps({'phase': 'holdout_fix_error', 'error': str(e)[:200]})}\n\n"
                break

            # Extract code from fences if present
            code_match = _re.search(r'```python\n(.*?)```', fixed_impl, _re.DOTALL)
            if code_match:
                implementation = code_match.group(1).strip()
            elif len(fixed_impl.strip()) > 50:
                implementation = fixed_impl.strip()

            yield f"data: {json.dumps({'phase': 'holdout_fix_done', 'attempt': fix_attempt, 'implementation': implementation})}\n\n"

            # Re-test holdout scenarios
            yield f"data: {json.dumps({'phase': 'holdout_retest', 'attempt': fix_attempt, 'status': f'Re-testing holdout scenarios after fix {fix_attempt}...'})}\n\n"

            scenario_results = []
            try:
                for chunk in _call_llm(
                    "You evaluate code against behavioral scenarios. Return only valid JSON.",
                    f"""Here is a Python implementation:

```python
{implementation}
```

Here are holdout behavioral scenarios it must satisfy. The builder never saw these.
For each scenario, state PASS or FAIL with a detailed explanation.

## Holdout Scenarios
{scenarios}

Return a JSON array: [{{"scenario": "description", "verdict": "PASS|FAIL", "reason": "detailed explanation"}}]"""
                ):
                    pass
                test_result = _call_llm._result
                json_match = _re.search(r'\[.*\]', test_result, _re.DOTALL)
                if json_match:
                    scenario_results = json.loads(json_match.group())
                else:
                    scenario_results = [{"scenario": "parse error", "verdict": "UNKNOWN", "reason": test_result[:200]}]
            except Exception as e:
                scenario_results = [{"scenario": "error", "verdict": "ERROR", "reason": str(e)[:200]}]

            failed_scenarios = [s for s in scenario_results if s.get("verdict") != "PASS"]

            yield f"data: {json.dumps({'phase': 'holdout_retest_done', 'attempt': fix_attempt, 'scenarios': scenario_results, 'failed': len(failed_scenarios), 'total': len(scenario_results)})}\n\n"

        # After fix loop: check if still failing
        if failed_scenarios:
            n_failed = len(failed_scenarios)
            n_total = len(scenario_results)
            yield f"data: {json.dumps({'phase': 'test_gate_fail', 'failed': n_failed, 'total': n_total, 'attempts_used': fix_attempt, 'max_attempts': max_fix_attempts, 'message': f'{n_failed}/{n_total} scenario(s) still failing after {fix_attempt} fix attempts. You can edit the spec/scenarios and re-run, or continue to council anyway.'})}\n\n"
            # Save session with failure status
            try:
                db = get_db()
                db.execute(
                    "INSERT OR REPLACE INTO sessions (id, prompt, spec, scenarios, implementation, tests, scenario_results, verdict, model, status) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (session_id, prompt_text, spec_text, scenarios, implementation, tests,
                     json.dumps(scenario_results), "SCENARIO_FAIL", model, "scenario_fail")
                )
                db.commit()
                db.close()
            except Exception:
                pass
            yield "data: {\"done\": true}\n\n"
            return
        else:
            yield f"data: {json.dumps({'phase': 'test_done', 'scenarios': scenario_results, 'fixed_after': fix_attempt if fix_attempt > 0 else 0})}\n\n"

        # ── Phase 3: COUNCIL (5-dimension, decimal scoring) ─────
        yield f"data: {json.dumps({'phase': 'council', 'status': 'Running 5-agent council evaluation...', 'min_threshold': min_threshold})}\n\n"

        council_scores = {}
        for dim in dimensions:
            yield f"data: {json.dumps({'phase': 'council', 'dimension': dim, 'status': f'Evaluating {dim}...'})}\n\n"

            eval_prompt = f"""Evaluate this Python implementation for **{dim}**.

## Specification
{spec_text}

## Implementation
```python
{implementation}
```

Score on a scale of 1.0 to 5.0 (use decimals like 4.2 or 3.75).
Provide detailed feedback, list strengths and improvements.

Return ONLY a JSON object:
{{"score": <float>, "feedback": "<detailed 2-3 sentences>", "strengths": ["..."], "improvements": ["..."]}}"""

            try:
                for chunk in _call_llm(council_system.format(dimension=dim), eval_prompt):
                    pass
                score_text = _call_llm._result

                json_match = _re.search(r'\{.*\}', score_text, _re.DOTALL)
                if json_match:
                    score_data = json.loads(json_match.group())
                    # Ensure score is float
                    score_data["score"] = round(float(score_data.get("score", 0)), 2)
                    council_scores[dim] = score_data
                else:
                    council_scores[dim] = {"score": 0.0, "feedback": "Could not parse", "strengths": [], "improvements": []}
            except Exception as e:
                council_scores[dim] = {"score": 0.0, "feedback": str(e)[:200], "strengths": [], "improvements": []}

            yield f"data: {json.dumps({'phase': 'council_score', 'dimension': dim, 'score': council_scores[dim]})}\n\n"

        # ── Phase 4: VERDICT (configurable threshold) ───────────
        avg_score = round(sum(s.get("score", 0) for s in council_scores.values()) / max(len(council_scores), 1), 2)
        all_pass = all(s.get("score", 0) >= min_threshold for s in council_scores.values())
        verdict = "PASS" if all_pass else "FAIL"

        yield f"data: {json.dumps({'phase': 'verdict', 'verdict': verdict, 'avg': avg_score, 'min_threshold': min_threshold, 'scores': council_scores})}\n\n"

        # Save session
        try:
            db = get_db()
            db.execute(
                "INSERT OR REPLACE INTO sessions (id, prompt, spec, scenarios, implementation, tests, scenario_results, council_scores, verdict, avg_score, min_threshold, model, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (session_id, prompt_text, spec_text, scenarios, implementation, tests,
                 json.dumps(scenario_results), json.dumps(council_scores),
                 verdict, avg_score, min_threshold, model, "complete")
            )
            db.commit()
            db.close()
        except Exception:
            pass

        yield "data: {\"done\": true}\n\n"

    return Response(
        stream_with_context(stream()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/factory/sessions")
def api_factory_sessions():
    """List all saved factory sessions."""
    db = get_db()
    rows = db.execute(
        "SELECT id, created_at, prompt, verdict, avg_score, min_threshold, model, status FROM sessions ORDER BY created_at DESC LIMIT 50"
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/factory/sessions/<session_id>")
def api_factory_session(session_id: str):
    """Load a specific factory session."""
    db = get_db()
    row = db.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone()
    db.close()
    if not row:
        return jsonify({"error": "Session not found"}), 404
    data = dict(row)
    # Parse JSON fields
    for field in ("scenario_results", "council_scores"):
        if data.get(field):
            try:
                data[field] = json.loads(data[field])
            except (json.JSONDecodeError, TypeError):
                pass
    return jsonify(data)


@app.route("/compare")
def compare_page():
    """Primitive comparison mode."""
    names = request.args.get("p", "").split(",")
    names = [n.strip() for n in names if n.strip()]

    primitives = []
    for name in names[:4]:  # max 4
        for lvl in range(11):
            spec = read_spec(lvl, name)
            if spec:
                scores = load_scores()
                prim_scores = get_scores_for_primitive(scores, lvl, name)
                impl = {}
                for lang in LANGUAGES:
                    code = read_implementation(lang, lvl, name)
                    if code:
                        impl[lang] = code
                primitives.append({
                    "name": name,
                    "level": lvl,
                    "meta": LEVEL_META.get(lvl, {}),
                    "spec": spec,
                    "scores": prim_scores,
                    "implementations": impl,
                })
                break

    return render_template("compare.html", primitives=primitives)


# ---------------------------------------------------------------------------
# Brewing Innovation Algebra
# ---------------------------------------------------------------------------

def _brewing_stats() -> dict:
    """Load stats from the built brewing data JSON files."""
    data_dir = BREWING_UI_DIST.parent / "src" / "data"
    stats: dict = {"spec_count": 0, "op_count": 0, "log_count": 0, "coverage_pct": 0}
    try:
        with open(data_dir / "specs.json") as f:
            specs = json.load(f)
            stats["spec_count"] = len(specs)
        with open(data_dir / "operators.json") as f:
            ops = json.load(f)
            stats["op_count"] = len(ops)
        with open(data_dir / "logs.json") as f:
            logs = json.load(f)
            stats["log_count"] = len(logs)
        with open(data_dir / "novelty.json") as f:
            novelty = json.load(f)
            cells = novelty.get("cells", [])
            total = len(cells)
            explored = sum(1 for c in cells if c.get("status") == "explored")
            partial = sum(1 for c in cells if c.get("status") == "partial")
            stats["coverage_pct"] = round(((explored + partial * 0.5) / total) * 100) if total else 0
        # Build layers for the portal template
        LAYER_META = [
            {"num": 1, "label": "Product", "desc": "What's in the glass", "color": "#0080ff"},
            {"num": 2, "label": "Encounter", "desc": "How it's experienced", "color": "#e8a020"},
            {"num": 3, "label": "Institution", "desc": "Who makes it and how", "color": "#1fb860"},
            {"num": 4, "label": "Meta", "desc": "How we know what we know", "color": "#9b6dff"},
        ]
        layers = []
        for lm in LAYER_META:
            layer_ops = [o for o in ops if o.get("layer") == lm["num"]]
            layers.append({**lm, "operators": layer_ops})
        stats["layers"] = layers
    except Exception:
        stats["layers"] = []
    return stats


@app.route("/")
def root_redirect():
    """Redirect root to the brewing app."""
    from flask import redirect
    return redirect("/brewing/app/")


@app.route("/brewing/")
@app.route("/brewing")
def brewing_portal():
    """Brewing Innovation Algebra portal page."""
    stats = _brewing_stats()
    return render_template("brewing.html", **stats)


@app.route("/brewing/app/")
@app.route("/brewing/app")
def brewing_app_index():
    """Serve the Astro static site index."""
    if not BREWING_UI_DIST.exists():
        return "Brewing UI not built. Run: cd brewing/ui && npm run build", 503
    return send_from_directory(str(BREWING_UI_DIST), "index.html")


@app.route("/brewing/app/<path:filename>")
def brewing_app_static(filename: str):
    """Serve Astro static assets — handles sub-routes like /brewing/app/heatmap/."""
    if not BREWING_UI_DIST.exists():
        return "Brewing UI not built.", 503
    filepath = BREWING_UI_DIST / filename
    # Directory route (e.g., heatmap/) → serve index.html inside it
    if filepath.is_dir():
        return send_from_directory(str(filepath), "index.html")
    return send_from_directory(str(BREWING_UI_DIST), filename)


# ---------------------------------------------------------------------------
# Brewing API
# ---------------------------------------------------------------------------

BREWING_INNOVATION_DIR = ROOT / "brewing" / "innovation"
BREWING_LOGS_DIR = BREWING_INNOVATION_DIR / "logs"
BREWING_DATA_DIR = ROOT / "brewing" / "ui" / "src" / "data"
BREWING_BUILD_SCRIPT = ROOT / "brewing" / "ui" / "src" / "scripts" / "build-data.mjs"


def _set_fm_field(text: str, key: str, value: str) -> str:
    """Insert or replace a frontmatter key: value line (single-line values only)."""
    pattern = rf"^({re.escape(key)}:\s*)(.*)$"
    new_text, n = re.subn(pattern, rf"\g<1>{value}", text, flags=re.MULTILINE)
    if n == 0:
        new_text = re.sub(r"(^---\n[\s\S]*?)(---)", rf"\1{key}: {value}\n\2", text, count=1)
    return new_text


def _parse_range(range_str: str):
    """Parse a spec range string → (min_val, max_val) floats or (None, None).

    Handles: '1.068–1.082', '25–35', '8.0–9.5%', '3.8–4.5', '64–66°C', '60–90 min'
    """
    cleaned = re.sub(r"[%°C\svol]|min$|weeks?$|at.*$", "", range_str.strip(), flags=re.IGNORECASE)
    cleaned = cleaned.replace("–", "-").replace("—", "-")
    m = re.match(r"^([\d.]+)-([\d.]+)$", cleaned)
    if m:
        try:
            return float(m.group(1)), float(m.group(2))
        except ValueError:
            pass
    try:
        v = float(cleaned)
        return v, v
    except ValueError:
        return None, None


def _get_spec_params_internal(slug: str) -> dict | None:
    """Return {param_key: {range, reference}} for a spec slug, or None."""
    slug_clean = slug.lower().split("/")[0]
    specs_root = ROOT / "brewing" / "specs"
    spec_file = None
    for md_file in specs_root.rglob("spec.md"):
        if md_file.parent.name == slug_clean:
            spec_file = md_file
            break
    if not spec_file:
        return None
    text = spec_file.read_text(encoding="utf-8")
    params: dict = {}
    table_match = re.search(
        r"## Recipe Parameters\n\n\|[^\n]+\|\n\|[^\n]+\|\n((?:\|[^\n]+\|\n?)*)",
        text
    )
    if table_match:
        for row in table_match.group(1).strip().split("\n"):
            cells = [c.strip() for c in row.split("|") if c.strip()]
            if len(cells) >= 2:
                params[cells[0]] = {
                    "range": cells[1],
                    "reference": cells[2] if len(cells) >= 3 else "",
                }
    return params or None


def _scan_accepted_directions() -> dict:
    """Return {(spec_slug, parameter): [(log_id, direction)]} for all accepted proposals across all logs."""
    result: dict = {}
    if not BREWING_LOGS_DIR.exists():
        return result
    for md_file in BREWING_LOGS_DIR.rglob("*.md"):
        if md_file.name == "TEMPLATE.md":
            continue
        try:
            text = md_file.read_text(encoding="utf-8")
        except Exception:
            continue
        fm_m = re.match(r"^---\n([\s\S]*?)\n---", text)
        if not fm_m:
            continue
        fm: dict = {}
        for line in fm_m.group(1).split("\n"):
            kv = line.split(":", 1)
            if len(kv) == 2:
                fm[kv[0].strip()] = kv[1].strip()
        raw = fm.get("amendment_proposals", "")
        if not raw:
            continue
        lid = fm.get("id", md_file.stem)
        try:
            proposals = json.loads(raw)
        except Exception:
            continue
        for p in proposals:
            if p.get("resolution") != "accept":
                continue
            key = (p.get("spec", ""), p.get("parameter", ""))
            dir_ = p.get("direction", "")
            result.setdefault(key, []).append((lid, dir_))
    return result


_CONTRADICTING_DIRS = {
    "below_lower": {"above_upper"},
    "above_upper": {"below_lower"},
}


def _generate_proposals(spec_params: dict, observed: dict, spec_slug: str) -> list:
    """Compare observed param values against spec ranges; return amendment proposal list."""
    proposals = []
    accepted_dirs = _scan_accepted_directions()
    for obs_key, obs_raw in observed.items():
        try:
            obs_val = float(obs_raw)
        except (ValueError, TypeError):
            continue
        # Match spec param by case-insensitive key
        spec_key = spec_entry = None
        for k, v in spec_params.items():
            if k.lower().replace(" ", "_") == obs_key.lower().replace(" ", "_") \
                    or k.lower() == obs_key.lower():
                spec_key, spec_entry = k, v
                break
        if not spec_entry:
            continue
        range_min, range_max = _parse_range(spec_entry.get("range", ""))
        if range_min is None:
            continue

        within = range_min <= obs_val <= range_max
        orig_range = spec_entry["range"]
        # Detect separator
        sep = "–" if "–" in orig_range else ("-" if "-" in orig_range else "–")

        def same_precision(boundary_str: str, val: float) -> str:
            decimals = len(boundary_str.split(".")[-1]) if "." in boundary_str else 0
            return f"{val:.{decimals}f}"

        if not within:
            parts = orig_range.replace("–", "-").replace("—", "-").split("-")
            lo_str = parts[0].strip()
            hi_str = parts[-1].strip() if len(parts) > 1 else lo_str
            if obs_val < range_min:
                new_lo = same_precision(lo_str, obs_val)
                suggested_range = f"{new_lo}{sep}{hi_str}"
                direction = "below_lower"
                suggestion = (
                    f"Observed {obs_val} is below the lower bound of {range_min}. "
                    f"Consider reducing lower bound. Suggested range: {suggested_range}"
                )
            else:
                new_hi = same_precision(hi_str, obs_val)
                suggested_range = f"{lo_str}{sep}{new_hi}"
                direction = "above_upper"
                suggestion = (
                    f"Observed {obs_val} exceeds the upper bound of {range_max}. "
                    f"Consider extending upper bound. Suggested range: {suggested_range}"
                )
        else:
            suggested_range = None
            mid = (range_min + range_max) / 2
            if obs_val < mid:
                direction, suggestion = "lower_half", (
                    f"Observed {obs_val} is within range ({orig_range}), lower half. "
                    "Confirms lower bound; upper bound unverified by this observation."
                )
            else:
                direction, suggestion = "upper_half", (
                    f"Observed {obs_val} confirms range ({orig_range}). No update required."
                )

        # Contradiction detection: flag if prior accepted proposals pulled this param the other way
        prior_accepted = accepted_dirs.get((spec_slug, spec_key), [])
        contradicts = [
            lid for lid, d in prior_accepted
            if d in _CONTRADICTING_DIRS.get(direction, set())
        ]

        proposals.append({
            "spec": spec_slug,
            "parameter": spec_key,
            "current_range": orig_range,
            "reference": spec_entry.get("reference", ""),
            "observed": obs_val,
            "within_range": within,
            "direction": direction,
            "suggestion": suggestion,
            "suggested_range": suggested_range,
            "contradicts": contradicts if contradicts else None,
            "resolution": None,
            "resolved_at": None,
            "rationale": None,
        })
    return proposals


def _gate_check(fm: dict, target_status: str) -> list[str]:
    """Return gate blockers for a status transition. Empty list = transition allowed.

    Gates (Phase 4):
      hypothesis → brewed    : mechanism + failure_mode + success_criteria required
      brewed     → assessed  : sensory_score required
      assessed   → confirmed : sensory_score ≥ 4.0 + evidence_for + all proposals reviewed
      closed / abandoned     : terminal — no further transitions
    """
    blockers: list[str] = []
    from_status = fm.get("status", "")

    if from_status == target_status:
        return [f"Already at status: {target_status}"]
    if from_status in ("closed", "abandoned"):
        return [f"Cannot transition from terminal status: {from_status}"]

    if not fm.get("operator", "").strip():
        blockers.append("operator field is missing")
    if not fm.get("base_spec", "").strip():
        blockers.append("base_spec field is missing")

    if from_status == "hypothesis" and target_status == "brewed":
        if not fm.get("mechanism", "").strip():
            blockers.append("mechanism is empty — describe the causal change being brewed")
        if not fm.get("failure_mode", "").strip():
            blockers.append("failure_mode is empty — define what result would falsify this hypothesis")
        if not fm.get("success_criteria", "").strip():
            blockers.append("success_criteria is empty — define measurable criteria before brewing")

    elif from_status == "brewed" and target_status == "assessed":
        if not fm.get("sensory_score", "").strip():
            blockers.append("sensory_score is required before moving to assessed")

    elif from_status == "assessed" and target_status == "confirmed":
        score_raw = fm.get("sensory_score", "").strip()
        if not score_raw:
            blockers.append("sensory_score is required")
        else:
            try:
                if float(score_raw) < 4.0:
                    blockers.append(f"Score {score_raw} is below the 4.0 threshold for confirmation")
            except ValueError:
                blockers.append("sensory_score is not a valid number")

        if not fm.get("evidence_for", "").strip():
            blockers.append("evidence_for is empty — specify which spec parameters this log tested")

        raw_ap = fm.get("amendment_proposals", "").strip()
        if raw_ap:
            try:
                proposals = json.loads(raw_ap)
                unreviewed = [p for p in proposals if not p.get("resolution")]
                if unreviewed:
                    n = len(unreviewed)
                    blockers.append(
                        f"{n} amendment proposal{'s' if n > 1 else ''} still unreviewed — "
                        "accept, defer, or reject each before confirming"
                    )
            except Exception:
                pass

    return blockers


def _increment_evidence_count(spec_slug: str, parameter: str) -> None:
    """Increment evidence_counts[parameter] in spec frontmatter (stored as JSON string)."""
    slug_clean = spec_slug.lower()
    specs_root = ROOT / "brewing" / "specs"
    spec_file = None
    for md_file in specs_root.rglob("spec.md"):
        if md_file.parent.name == slug_clean:
            spec_file = md_file
            break
    if not spec_file:
        return
    text = spec_file.read_text(encoding="utf-8")
    fm_m = re.match(r"^---\n([\s\S]*?)\n---", text)
    fm: dict = {}
    if fm_m:
        for line in fm_m.group(1).split("\n"):
            kv = line.split(":", 1)
            if len(kv) == 2:
                fm[kv[0].strip()] = kv[1].strip()
    raw = fm.get("evidence_counts", "")
    try:
        counts: dict = json.loads(raw) if raw else {}
    except Exception:
        counts = {}
    counts[parameter] = counts.get(parameter, 0) + 1
    text = _set_fm_field(text, "evidence_counts", json.dumps(counts, separators=(",", ":")))
    spec_file.write_text(text, encoding="utf-8")


def _update_spec_parameter(spec_slug: str, parameter: str, new_range: str, amended_by: str) -> bool:
    """Surgical update of a Recipe Parameters table row and last_amended_by in a spec file."""
    slug_clean = spec_slug.lower()
    specs_root = ROOT / "brewing" / "specs"
    spec_file = None
    for md_file in specs_root.rglob("spec.md"):
        if md_file.parent.name == slug_clean:
            spec_file = md_file
            break
    if not spec_file:
        return False

    text = spec_file.read_text(encoding="utf-8")

    # Replace the matching table row's range cell
    # Row format: | OG | 1.068–1.082 | 1.072 |
    def replace_row(m: re.Match) -> str:
        cells = m.group(0).split("|")
        if len(cells) >= 4 and cells[1].strip().lower() == parameter.lower():
            cells[2] = f" {new_range} "
            return "|".join(cells)
        return m.group(0)

    text = re.sub(r"\|[^\n|]+\|[^\n|]+\|[^\n|]*\|", replace_row, text)
    text = _set_fm_field(text, "last_amended_by", amended_by)
    spec_file.write_text(text, encoding="utf-8")
    return True


def _rebuild_brewing_data():
    """Re-run build-data.mjs to regenerate JSON files."""
    import subprocess
    result = subprocess.run(
        ["node", str(BREWING_BUILD_SCRIPT)],
        capture_output=True, text=True,
        cwd=str(ROOT / "brewing" / "ui")
    )
    return result.returncode == 0, result.stdout + result.stderr


def _find_log_file(log_id: str) -> Path | None:
    """Find a log markdown file by its frontmatter id field."""
    for md_file in BREWING_LOGS_DIR.rglob("*.md"):
        if md_file.name == "TEMPLATE.md":
            continue
        text = md_file.read_text(encoding="utf-8")
        m = re.search(r"^id:\s*(.+)$", text, re.MULTILINE)
        if m and m.group(1).strip() == log_id:
            return md_file
    return None


@app.route("/brewing/api/log/<log_id>/evaluate", methods=["PUT"])
def brewing_log_evaluate(log_id: str):
    """Update a log's evaluation fields and generate parameter-level amendment proposals."""
    data = request.get_json(force=True, silent=True) or {}
    status = data.get("status", "").strip()
    sensory_score = data.get("sensory_score")
    notes = data.get("notes", "").strip()
    observed_params = data.get("observed_params") or {}  # {og: 1.074, fg: 1.010, ...}
    criteria_outcomes = data.get("criteria_outcomes")  # [{index, met}] or None

    log_file = _find_log_file(log_id)
    if not log_file:
        return jsonify({"ok": False, "error": f"Log not found: {log_id}"}), 404

    text = log_file.read_text(encoding="utf-8")

    if status:
        # --- Phase 4: server-side gate enforcement ---
        fm_current: dict = {}
        fm_m = re.match(r"^---\n([\s\S]*?)\n---", text)
        if fm_m:
            for line in fm_m.group(1).split("\n"):
                kv = line.split(":", 1)
                if len(kv) == 2:
                    fm_current[kv[0].strip()] = kv[1].strip()
        blockers = _gate_check(fm_current, status)
        if blockers:
            return jsonify({"ok": False, "blockers": blockers, "error": "Gate requirements not met"}), 422
        text = _set_fm_field(text, "status", status)
    if sensory_score is not None:
        try:
            score_val = float(sensory_score)
            text = _set_fm_field(text, "sensory_score", f"{score_val:.1f}")
        except (ValueError, TypeError):
            pass
    if notes:
        if "## Evaluation Notes" in text:
            text = re.sub(
                r"## Evaluation Notes\n[\s\S]*?(?=\n##|\Z)",
                f"## Evaluation Notes\n{notes}\n\n",
                text
            )
        else:
            text = text.rstrip() + f"\n\n## Evaluation Notes\n{notes}\n"

    # Generate parameter-level amendment proposals from observed values
    proposals: list = []
    if observed_params and isinstance(observed_params, dict):
        fm: dict = {}
        fm_m = re.match(r"^---\n([\s\S]*?)\n---", text)
        if fm_m:
            for line in fm_m.group(1).split("\n"):
                kv = line.split(":", 1)
                if len(kv) == 2:
                    fm[kv[0].strip()] = kv[1].strip()
        base_spec = fm.get("base_spec", "")
        if base_spec:
            spec_slug = base_spec.split(",")[0].strip().split("/")[0].lower()
            spec_params = _get_spec_params_internal(spec_slug)
            if spec_params:
                proposals = _generate_proposals(spec_params, observed_params, spec_slug)
                if proposals:
                    text = _set_fm_field(
                        text, "amendment_proposals",
                        json.dumps(proposals, separators=(",", ":"))
                    )

    # Store criteria outcomes if provided, with datestamp for drift tracking
    if criteria_outcomes and isinstance(criteria_outcomes, list):
        from datetime import date as _date
        text = _set_fm_field(
            text, "criteria_outcomes",
            json.dumps(criteria_outcomes, separators=(",", ":"))
        )
        text = _set_fm_field(text, "criteria_outcomes_date", _date.today().isoformat())

    log_file.write_text(text, encoding="utf-8")
    ok, output = _rebuild_brewing_data()
    return jsonify({
        "ok": ok, "rebuilt": ok,
        "amendment_proposals": proposals,
        "output": output[:500] if output else "",
    })


@app.route("/brewing/api/log/<log_id>/amendment/resolve", methods=["POST"])
def brewing_amendment_resolve(log_id: str):
    """Record accept/reject/defer on a stored amendment proposal; on accept, write back to spec."""
    from datetime import datetime as _dt
    data = request.get_json(force=True, silent=True) or {}
    try:
        index = int(data.get("index", 0))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "index must be an integer"}), 400
    resolution = data.get("resolution", "").strip()
    rationale = data.get("rationale", "").strip()

    if resolution not in ("accept", "reject", "defer"):
        return jsonify({"ok": False, "error": "resolution must be accept|reject|defer"}), 400

    log_file = _find_log_file(log_id)
    if not log_file:
        return jsonify({"ok": False, "error": f"Log not found: {log_id}"}), 404

    text = log_file.read_text(encoding="utf-8")

    # Read stored proposals
    fm_m = re.match(r"^---\n([\s\S]*?)\n---", text)
    fm: dict = {}
    if fm_m:
        for line in fm_m.group(1).split("\n"):
            kv = line.split(":", 1)
            if len(kv) == 2:
                fm[kv[0].strip()] = kv[1].strip()

    raw = fm.get("amendment_proposals", "")
    try:
        proposals: list = json.loads(raw) if raw else []
    except Exception:
        return jsonify({"ok": False, "error": "No valid amendment proposals found on this log"}), 400

    if index < 0 or index >= len(proposals):
        return jsonify({"ok": False, "error": f"Proposal index {index} out of range (have {len(proposals)})"}), 400

    proposals[index]["resolution"] = resolution
    proposals[index]["resolved_at"] = _dt.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    if rationale:
        proposals[index]["rationale"] = rationale

    text = _set_fm_field(text, "amendment_proposals", json.dumps(proposals, separators=(",", ":")))
    log_file.write_text(text, encoding="utf-8")

    # Writeback: on accept, update spec file
    if resolution == "accept":
        p = proposals[index]
        # Increment evidence_count for this parameter regardless of range change
        _increment_evidence_count(spec_slug=p["spec"], parameter=p["parameter"])
        if p.get("suggested_range"):
            _update_spec_parameter(
                spec_slug=p["spec"],
                parameter=p["parameter"],
                new_range=p["suggested_range"],
                amended_by=log_id,
            )

    # Triggered consequences: on accept, find related in-progress logs on same spec
    affected_logs: list = []
    if resolution == "accept":
        accepted_spec = proposals[index].get("spec", "")
        if accepted_spec and BREWING_LOGS_DIR.exists():
            for md_file in BREWING_LOGS_DIR.rglob("*.md"):
                if md_file.name == "TEMPLATE.md":
                    continue
                try:
                    t = md_file.read_text(encoding="utf-8")
                except Exception:
                    continue
                afm_m = re.match(r"^---\n([\s\S]*?)\n---", t)
                if not afm_m:
                    continue
                afm: dict = {}
                for line in afm_m.group(1).split("\n"):
                    kv = line.split(":", 1)
                    if len(kv) == 2:
                        afm[kv[0].strip()] = kv[1].strip()
                aid = afm.get("id", "")
                if not aid or aid == log_id:
                    continue
                astatus = afm.get("status", "")
                if astatus in ("closed", "abandoned", "confirmed"):
                    continue
                aspec_raw = afm.get("base_spec", "")
                aspec_slugs = [s.strip().split("/")[0] for s in aspec_raw.split(",")]
                if accepted_spec in aspec_slugs:
                    title_m = re.search(r"^#\s+(.+)$", t, re.MULTILINE)
                    affected_logs.append({
                        "id": aid,
                        "title": title_m.group(1).strip() if title_m else aid,
                        "status": astatus,
                    })

    ok, output = _rebuild_brewing_data()
    return jsonify({
        "ok": ok,
        "proposals": proposals,
        "affected_logs": affected_logs,
        "output": output[:300] if output else "",
    })


@app.route("/brewing/api/experiment/create", methods=["POST"])
def brewing_experiment_create():
    """Create a new experiment log file from scaffold parameters."""
    import uuid
    from datetime import date

    data = request.get_json(force=True, silent=True) or {}
    operator = data.get("operator", "").strip()
    base_spec = data.get("base_spec", "").strip()
    layer = int(data.get("layer", 1))
    title = data.get("title", "").strip()
    brewer = data.get("brewer", "house").strip()
    mechanism = data.get("mechanism", "").strip()
    expected_delta = data.get("expected_delta", "").strip()
    failure_mode = data.get("failure_mode", "").strip()
    success_criteria = data.get("success_criteria", "").strip()
    criteria = data.get("criteria")  # [{text, axis}] array from guide wizard
    prior_log = data.get("prior_log", "").strip() or "null"
    batch_size = data.get("batch_size", "").strip()

    if not operator or not title:
        return jsonify({"ok": False, "error": "operator and title are required"}), 400

    today = date.today().isoformat()
    short_id = str(uuid.uuid4())[:8]
    log_id = f"{operator}-{short_id}"
    safe_title = re.sub(r"[^a-z0-9-]", "-", title.lower())[:48].strip("-")
    filename = f"{operator}-{safe_title}.md"

    batch_line = f"\nbatch_size: {batch_size}" if batch_size else ""

    # Serialize structured criteria to frontmatter JSON; fall back to free-text
    criteria_line = ""
    if criteria and isinstance(criteria, list) and len(criteria) > 0:
        valid_criteria = [c for c in criteria if isinstance(c, dict) and c.get("text", "").strip()]
        if valid_criteria:
            criteria_line = f"\ncriteria: {json.dumps(valid_criteria, separators=(',', ':'))}"
            # If no free-text success_criteria, synthesize from structured list
            if not success_criteria:
                success_criteria = "; ".join(c["text"] for c in valid_criteria)

    mech_block = mechanism or "[How does this operator create the expected change?]"
    delta_block = expected_delta or "[What specific sensory or measurable change do you expect?]"
    fail_block = failure_mode or "[What result would falsify this hypothesis?]"
    success_block = success_criteria or "[Define measurable or sensory criteria for success.]"

    # Determine spec level for reference link
    spec_parts = base_spec.split("/")
    spec_slug = spec_parts[0]
    spec_level = spec_parts[1].lower() if len(spec_parts) > 1 else "ln"

    content = f"""---
id: {log_id}
date: {today}
brewer: {brewer}
layer: {layer}
operator: {operator}
base_spec: {base_spec}
prior_log: {prior_log}
status: hypothesis
sensory_score: null{batch_line}{criteria_line}
---

# {title}

## Hypothesis

**Expression:** `{operator}(recipe: {base_spec})`

**Mechanism:**
{mech_block}

**Expected delta:**
{delta_block}

**Failure mode:**
{fail_block}

**Success criteria:**
{success_block}

## Brew Day Plan

- [ ] Water chemistry adjusted to style profile
- [ ] Mash temperature logged at start and end
- [ ] Pre-boil gravity measured
- [ ] OG measured and recorded at pitch
- [ ] Fermentation temperature logged daily
- [ ] FG confirmed before packaging
- [ ] Sensory at packaging

## Brew Record

| Parameter | Target | Actual |
|---|---|---|
| OG | — | |
| FG | — | |
| ABV | — | |
| Mash temp | — | |
| Pitch temp | — | |
| Peak temp | — | |

## Sensory Notes

### Packaging (Day 0)

[First impressions.]

### 2 weeks

[Changes from Day 0.]

### 4 weeks

[Final evaluation. Compare against hypothesis.]

## Evaluation Notes

[Overall conclusion: did the result match the hypothesis? What does this tell us about the spec?]

## Next

- Operator: {operator}
- Target spec: {base_spec}
- Parameter: [Which spec parameter did this experiment test?]
- Why: [What did we learn?]
"""

    out_dir = BREWING_LOGS_DIR / "examples"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / filename
    out_file.write_text(content, encoding="utf-8")

    ok, output = _rebuild_brewing_data()

    # Return full experiment data for the result view
    return jsonify({
        "ok": ok,
        "id": log_id,
        "file": str(out_file.relative_to(ROOT)),
        "filename": filename,
        "rebuilt": ok,
        "title": title,
        "operator": operator,
        "base_spec": base_spec,
        "layer": layer,
        "brewer": brewer,
        "date": today,
        "mechanism": mechanism,
        "expected_delta": expected_delta,
        "failure_mode": failure_mode,
        "success_criteria": success_criteria,
    })


@app.route("/brewing/api/logs", methods=["GET"])
def brewing_api_logs():
    """Return the current logs JSON."""
    logs_file = BREWING_DATA_DIR / "logs.json"
    if not logs_file.exists():
        return jsonify([])
    return jsonify(json.loads(logs_file.read_text()))


@app.route("/brewing/api/log/<log_id>", methods=["GET"])
def brewing_log_get(log_id: str):
    """Return a single log's full data."""
    # First check logs.json
    logs_file = BREWING_DATA_DIR / "logs.json"
    if logs_file.exists():
        logs = json.loads(logs_file.read_text())
        for log in logs:
            if log.get("id") == log_id:
                return jsonify({"ok": True, "log": log})
    # Fall back to scanning markdown
    log_file = _find_log_file(log_id)
    if not log_file:
        return jsonify({"ok": False, "error": f"Log not found: {log_id}"}), 404
    text = log_file.read_text(encoding="utf-8")
    # Parse frontmatter
    fm = {}
    fm_match = re.match(r"^---\n([\s\S]*?)\n---", text)
    if fm_match:
        for line in fm_match.group(1).split("\n"):
            kv = line.split(":", 1)
            if len(kv) == 2:
                fm[kv[0].strip()] = kv[1].strip()
    return jsonify({"ok": True, "log": fm})


@app.route("/brewing/api/spec/<path:slug>", methods=["GET"])
def brewing_spec_get(slug: str):
    """Return parsed recipe parameters for a spec slug."""
    slug_clean = slug.split("/")[0].lower()
    specs_root = ROOT / "brewing" / "specs"

    spec_file = None
    for md_file in specs_root.rglob("spec.md"):
        if md_file.parent.name == slug_clean:
            spec_file = md_file
            break

    if not spec_file:
        return jsonify({"ok": False, "error": f"Spec not found: {slug_clean}"}), 404

    text = spec_file.read_text(encoding="utf-8")

    # Parse Recipe Parameters table rows
    params: dict[str, dict] = {}
    table_match = re.search(
        r"## Recipe Parameters\n\n\|[^\n]+\|\n\|[^\n]+\|\n((?:\|[^\n]+\|\n?)*)",
        text
    )
    if table_match:
        for row in table_match.group(1).strip().split("\n"):
            cells = [c.strip() for c in row.split("|") if c.strip()]
            if len(cells) >= 2:
                key = cells[0]
                val_range = cells[1]
                ref = cells[2] if len(cells) >= 3 else ""
                params[key] = {"range": val_range, "reference": ref}

    # Parse Properties bullets for short range summaries
    properties: dict[str, str] = {}
    props_match = re.search(r"## Properties\n([\s\S]*?)(?=\n##|\Z)", text)
    if props_match:
        for line in props_match.group(1).split("\n"):
            m = re.match(r"^- \*\*(.+?)\*\*\s*[—\-]\s*(.+?)(?:;|$)", line)
            if m:
                properties[m.group(1).strip()] = m.group(2).strip()

    # Pull frontmatter fields
    fm: dict[str, str] = {}
    fm_match = re.match(r"^---\n([\s\S]*?)\n---", text)
    if fm_match:
        for line in fm_match.group(1).split("\n"):
            kv = line.split(":", 1)
            if len(kv) == 2:
                fm[kv[0].strip()] = kv[1].strip()

    raw_ec = fm.get("evidence_counts", "")
    try:
        evidence_counts: dict = json.loads(raw_ec) if raw_ec else {}
    except Exception:
        evidence_counts = {}

    return jsonify({
        "ok": True,
        "slug": slug_clean,
        "level": fm.get("level", ""),
        "params": params,
        "properties": properties,
        "evidence_counts": evidence_counts,
        "last_amended_by": fm.get("last_amended_by", ""),
    })


@app.route("/brewing/api/logs/query", methods=["GET"])
def brewing_logs_query():
    """Filter query over all logs.

    Query params (all optional, combinable):
      operator   — exact operator slug
      status     — comma-separated statuses (e.g. confirmed,assessed)
      spec       — spec slug present in base_spec
      score_min  — minimum sensory_score (inclusive)
      score_max  — maximum sensory_score (inclusive)
      layer      — layer number
      brewer     — brewer name
      q          — free-text match against title + mechanism + hypothesis_preview
      parameter  — parameter name present in evidence_for
      sort       — date_asc | date_desc (default) | score_asc | score_desc
    """
    logs_file = BREWING_DATA_DIR / "logs.json"
    if not logs_file.exists():
        return jsonify({"ok": True, "logs": [], "count": 0})
    all_logs: list[dict] = json.loads(logs_file.read_text())

    operator  = (request.args.get("operator") or "").strip().lower()
    statuses  = [s.strip() for s in (request.args.get("status") or "").split(",") if s.strip()]
    spec      = (request.args.get("spec") or "").strip().lower()
    score_min = request.args.get("score_min")
    score_max = request.args.get("score_max")
    layer     = request.args.get("layer")
    brewer    = (request.args.get("brewer") or "").strip().lower()
    q         = (request.args.get("q") or "").strip().lower()
    parameter = (request.args.get("parameter") or "").strip().lower()
    sort      = (request.args.get("sort") or "date_desc").strip()

    try: score_min_f = float(score_min) if score_min else None
    except ValueError: score_min_f = None
    try: score_max_f = float(score_max) if score_max else None
    except ValueError: score_max_f = None
    try: layer_i = int(layer) if layer else None
    except ValueError: layer_i = None

    results = []
    for log in all_logs:
        if operator and (log.get("operator") or "").lower() != operator:
            continue
        if statuses and log.get("status") not in statuses:
            continue
        if spec:
            base = log.get("base_spec") or ""
            slugs = [t.strip().split("/")[0].lower() for t in base.split(",")]
            if not any(spec in s for s in slugs):
                continue
        if score_min_f is not None:
            sc = log.get("sensory_score")
            if sc is None or float(sc) < score_min_f:
                continue
        if score_max_f is not None:
            sc = log.get("sensory_score")
            if sc is None or float(sc) > score_max_f:
                continue
        if layer_i is not None and log.get("layer") != layer_i:
            continue
        if brewer and (log.get("brewer") or "").lower() != brewer:
            continue
        if q:
            hay = " ".join([
                log.get("title") or "", log.get("mechanism") or "",
                log.get("hypothesis_preview") or "", log.get("operator") or "",
                log.get("base_spec") or "",
            ]).lower()
            if q not in hay:
                continue
        if parameter:
            ef = (log.get("evidence_for") or "").lower().replace(" ", "_")
            if not any(parameter in p.strip() for p in ef.split(",")):
                continue
        results.append(log)

    def _score(l):
        s = l.get("sensory_score")
        return float(s) if s is not None else -1.0

    if sort == "date_asc":
        results.sort(key=lambda l: l.get("date") or "")
    elif sort == "score_desc":
        results.sort(key=_score, reverse=True)
    elif sort == "score_asc":
        results.sort(key=_score)
    else:
        results.sort(key=lambda l: l.get("date") or "", reverse=True)

    return jsonify({"ok": True, "count": len(results), "logs": results})


@app.route("/brewing/api/parameter-search", methods=["GET"])
def brewing_parameter_search():
    """Cross-entity search: find all logs that tested a specific spec parameter.

    Query params:
      parameter  — parameter name to search (required)
      spec       — spec slug to restrict search (optional)

    Returns logs where:
      - evidence_for field names this parameter (explicit designation)
      - amendment_proposals has a proposal with this parameter (observed measurement)
    """
    param_name = (request.args.get("parameter") or "").strip().lower()
    spec_filter = (request.args.get("spec") or "").strip().lower()

    if not param_name:
        return jsonify({"ok": False, "error": "parameter query arg is required"}), 400

    results: list[dict] = {}  # keyed by log_id to deduplicate

    for md_file in BREWING_LOGS_DIR.rglob("*.md"):
        if md_file.name == "TEMPLATE.md":
            continue
        try:
            text = md_file.read_text(encoding="utf-8")
        except Exception:
            continue
        fm_m = re.match(r"^---\n([\s\S]*?)\n---", text)
        if not fm_m:
            continue
        fm: dict = {}
        for line in fm_m.group(1).split("\n"):
            kv = line.split(":", 1)
            if len(kv) == 2:
                fm[kv[0].strip()] = kv[1].strip()

        log_id = fm.get("id", "")
        if not log_id:
            continue

        # Apply spec filter
        if spec_filter:
            base_specs = [s.strip().split("/")[0].lower() for s in fm.get("base_spec", "").split(",")]
            if spec_filter not in base_specs:
                continue

        title_m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        base_entry = {
            "id": log_id,
            "title": title_m.group(1).strip() if title_m else log_id,
            "status": fm.get("status", ""),
            "date": fm.get("date", ""),
            "operator": fm.get("operator", ""),
            "base_spec": fm.get("base_spec", ""),
            "sensory_score": fm.get("sensory_score", None),
            "evidence_types": [],
        }

        # Check evidence_for (explicit designation)
        ef_raw = fm.get("evidence_for", "")
        if ef_raw:
            ef_params = [p.strip().lower() for p in ef_raw.split(",")]
            if param_name in ef_params or any(param_name in p for p in ef_params):
                if log_id not in results:
                    results[log_id] = dict(base_entry)
                if "explicit" not in results[log_id]["evidence_types"]:
                    results[log_id]["evidence_types"].append("explicit")

        # Check amendment_proposals (observed measurement)
        raw_ap = fm.get("amendment_proposals", "")
        if raw_ap:
            try:
                proposals = json.loads(raw_ap)
                for p in proposals:
                    p_name = (p.get("parameter") or "").lower()
                    if param_name == p_name or param_name in p_name:
                        if log_id not in results:
                            results[log_id] = dict(base_entry)
                        entry = results[log_id]
                        if "observed" not in entry["evidence_types"]:
                            entry["evidence_types"].append("observed")
                        # Surface direction and resolution for the matching proposal
                        entry.setdefault("proposals", []).append({
                            "direction": p.get("direction"),
                            "within_range": p.get("within_range"),
                            "observed": p.get("observed"),
                            "suggested_range": p.get("suggested_range"),
                            "resolution": p.get("resolution"),
                        })
            except Exception:
                pass

    logs_out = sorted(results.values(), key=lambda x: x.get("date", ""), reverse=True)
    return jsonify({"ok": True, "parameter": param_name, "spec": spec_filter or None, "logs": logs_out})


# ---------------------------------------------------------------------------
# Scaffold runner
# ---------------------------------------------------------------------------

BREWING_INNOVATION_TOOLS_DIR = BREWING_INNOVATION_DIR / "tools"
SCAFFOLD_SCRIPT = BREWING_INNOVATION_TOOLS_DIR / "new_log.py"


@app.route("/brewing/api/scaffold", methods=["POST"])
def brewing_scaffold_run():
    """Run tools/new_log.py with given args and return stdout/stderr.

    Body: {operator, base_spec, title?, brewer?, layer?}
    """
    import subprocess
    data = request.get_json(force=True) or {}
    operator = (data.get("operator") or "").strip()
    base_spec = (data.get("base_spec") or "").strip()
    title = (data.get("title") or "").strip()
    brewer = (data.get("brewer") or "").strip()
    layer = str(data.get("layer") or "1")

    if not operator or not base_spec:
        return jsonify({"ok": False, "error": "operator and base_spec are required"}), 400
    if not SCAFFOLD_SCRIPT.exists():
        return jsonify({"ok": False, "error": "tools/new_log.py not found"}), 500

    cmd = [
        "python3", str(SCAFFOLD_SCRIPT),
        "--operator", operator,
        "--base-spec", base_spec,
        "--layer", layer,
    ]
    if title:
        cmd += ["--title", title]
    if brewer:
        cmd += ["--brewer", brewer]

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=15,
            cwd=str(BREWING_INNOVATION_DIR),
        )
        output = result.stdout + (("\n" + result.stderr) if result.stderr.strip() else "")
        return jsonify({
            "ok": result.returncode == 0,
            "output": output.strip(),
            "returncode": result.returncode,
        })
    except subprocess.TimeoutExpired:
        return jsonify({"ok": False, "error": "Script timed out after 15s"}), 500
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


# ---------------------------------------------------------------------------
# Heatmap proposals
# ---------------------------------------------------------------------------

BREWING_PROPOSALS_FILE = BREWING_INNOVATION_DIR / "proposals.json"


def _load_proposals() -> list[dict]:
    if BREWING_PROPOSALS_FILE.exists():
        try:
            return json.loads(BREWING_PROPOSALS_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return []


def _save_proposals(proposals: list[dict]) -> None:
    BREWING_PROPOSALS_FILE.write_text(json.dumps(proposals, indent=2), encoding="utf-8")


def _parse_novelty_cells() -> list[dict]:
    """Parse NOVELTY_MAP.md into [{spec_label, operator_label, status}]."""
    novelty_path = BREWING_INNOVATION_DIR / "NOVELTY_MAP.md"
    if not novelty_path.exists():
        return []
    cells: list[dict] = []
    headers: list[str] = []
    for line in novelty_path.read_text(encoding="utf-8").split("\n"):
        if not line.startswith("|"):
            headers = []
            continue
        if re.match(r"^\|[-| ]+\|$", line):
            continue
        cols = [c.strip() for c in line.split("|")[1:-1]]
        if not headers:
            headers = cols
        else:
            spec_label = cols[0] if cols else ""
            if not spec_label or spec_label.startswith("---"):
                continue
            for i in range(1, min(len(headers), len(cols))):
                op_label = headers[i]
                if not op_label:
                    continue
                val = cols[i] if i < len(cols) else ""
                status = "open"
                if re.search(r"explored", val, re.IGNORECASE):
                    status = "explored"
                elif re.search(r"partial", val, re.IGNORECASE):
                    status = "partial"
                cells.append({"spec_label": spec_label, "operator_label": op_label, "status": status})
    return cells


@app.route("/brewing/api/heatmap/proposals", methods=["GET"])
def brewing_heatmap_proposals_list():
    return jsonify({"ok": True, "proposals": _load_proposals()})


@app.route("/brewing/api/heatmap/propose", methods=["POST"])
def brewing_heatmap_propose():
    data = request.get_json(force=True) or {}
    spec_label = (data.get("spec_label") or "").strip()
    operator_label = (data.get("operator_label") or "").strip()
    note = (data.get("note") or "").strip()
    if not spec_label or not operator_label:
        return jsonify({"ok": False, "error": "spec_label and operator_label are required"}), 400
    proposals = _load_proposals()
    cell_key = f"{spec_label}||{operator_label}"
    if any(f"{p['spec_label']}||{p['operator_label']}" == cell_key for p in proposals):
        return jsonify({"ok": False, "error": "proposal already exists for this cell"}), 409
    import datetime as _dt
    proposal = {
        "id": f"prop-{int(time.time() * 1000) % 100000000:08d}",
        "spec_label": spec_label,
        "operator_label": operator_label,
        "proposed_at": _dt.date.today().isoformat(),
        "note": note,
    }
    proposals.append(proposal)
    _save_proposals(proposals)
    return jsonify({"ok": True, "proposal": proposal})


@app.route("/brewing/api/heatmap/proposal/<prop_id>", methods=["DELETE"])
def brewing_heatmap_proposal_delete(prop_id: str):
    proposals = _load_proposals()
    new_proposals = [p for p in proposals if p.get("id") != prop_id]
    if len(new_proposals) == len(proposals):
        return jsonify({"ok": False, "error": "proposal not found"}), 404
    _save_proposals(new_proposals)
    return jsonify({"ok": True})


@app.route("/brewing/api/heatmap/propose/random", methods=["GET"])
def brewing_heatmap_propose_random():
    import random as _random
    n = min(int(request.args.get("n", 3)), 20)
    cells = _parse_novelty_cells()
    proposals = _load_proposals()
    proposed_keys = {f"{p['spec_label']}||{p['operator_label']}" for p in proposals}
    open_cells = [c for c in cells if c["status"] == "open" and f"{c['spec_label']}||{c['operator_label']}" not in proposed_keys]
    picked = _random.sample(open_cells, min(n, len(open_cells)))
    # Save picked as proposals with empty notes
    import datetime as _dt
    today = _dt.date.today().isoformat()
    new_proposals = []
    for c in picked:
        pid = f"prop-{int(time.time() * 1000 + _random.randint(0, 9999)) % 100000000:08d}"
        p = {"id": pid, "spec_label": c["spec_label"], "operator_label": c["operator_label"], "proposed_at": today, "note": ""}
        proposals.append(p)
        new_proposals.append(p)
    _save_proposals(proposals)
    return jsonify({"ok": True, "proposals": new_proposals})


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Pre-warm the search index
    build_search_index()
    print("\n  uncode.it — Web Explorer")
    print("  http://127.0.0.1:5001\n")
    app.run(debug=True, port=5001)
