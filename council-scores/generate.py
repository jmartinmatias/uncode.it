#!/usr/bin/env python3
"""Generate council-scores/scores.json and council-scores/REPORT.md from evaluation data."""

import json
import os

# Score order: correctness, performance, security, elegance, composability
DIMS = ["correctness", "performance", "security", "elegance", "composability"]

def entry(scores, verdict):
    d = dict(zip(DIMS, scores))
    avg = round(sum(scores) / len(scores), 2)
    return {
        "initial": dict(d),
        "final": dict(d),
        "rounds": 1,
        "avg": avg,
        "verdict": verdict,
    }

data = {}

# --- TypeScript L0 ---
ts_l0 = {
    "identity":  ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "and":       ([5.0, 5.0, 4.8, 4.7, 4.8], "PASS"),
    "apply":     ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "clone":     ([4.7, 4.5, 4.6, 4.5, 4.8], "PASS"),
    "compare":   ([4.8, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "compose":   ([4.8, 4.8, 5.0, 4.5, 4.6], "PASS"),
    "constant":  ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "curry":     ([4.5, 4.7, 5.0, 4.3, 4.5], "FAIL"),
    "equals":    ([4.8, 4.7, 4.8, 4.6, 4.8], "PASS"),
    "flip":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "is-type":   ([4.8, 4.8, 5.0, 4.6, 4.7], "PASS"),
    "memoize":   ([4.6, 4.5, 4.5, 4.5, 4.7], "PASS"),
    "noop":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "not":       ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "nothing":   ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "or":        ([5.0, 5.0, 4.8, 4.7, 4.8], "PASS"),
    "pair":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "partial":   ([4.7, 5.0, 5.0, 4.5, 4.5], "PASS"),
    "tap":       ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
}
for name, (scores, verdict) in ts_l0.items():
    data[f"ts/L0/{name}"] = entry(scores, verdict)

# --- TypeScript L1 ---
ts_l1 = {
    "debounce":  ([4.7, 5.0, 5.0, 4.8, 4.5], "PASS"),
    "defer":     ([4.8, 5.0, 5.0, 4.8, 4.7], "PASS"),
    "fallback":  ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "filter":    ([4.8, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "guard":     ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "if-then":   ([4.7, 5.0, 5.0, 4.6, 4.7], "PASS"),
    "join":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "loop":      ([5.0, 4.8, 4.8, 4.6, 4.7], "PASS"),
    "map":       ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "memo":      ([4.7, 4.6, 4.6, 4.6, 4.7], "PASS"),
    "merge":     ([4.6, 4.7, 4.3, 4.4, 4.5], "FAIL"),
    "pipe":      ([4.8, 5.0, 5.0, 4.5, 4.5], "PASS"),
    "race":      ([4.8, 5.0, 5.0, 4.7, 4.7], "PASS"),
    "reduce":    ([4.8, 5.0, 5.0, 4.8, 4.8], "PASS"),
    "retry":     ([5.0, 5.0, 4.8, 5.0, 4.7], "PASS"),
    "select":    ([5.0, 5.0, 5.0, 5.0, 4.8], "PASS"),
    "split":     ([5.0, 5.0, 5.0, 4.6, 4.5], "PASS"),
    "tap-l1":    ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "throttle":  ([4.8, 5.0, 5.0, 4.8, 4.5], "PASS"),
    "timeout":   ([4.9, 5.0, 5.0, 4.8, 4.7], "PASS"),
    "try-catch": ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
}
for name, (scores, verdict) in ts_l1.items():
    data[f"ts/L1/{name}"] = entry(scores, verdict)

# --- TypeScript L2 ---
ts_l2 = {
    "batch":           ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "circuit-breaker": ([4.5, 5.0, 5.0, 4.5, 4.5], "PASS"),
    "emitter":         ([4.5, 4.5, 5.0, 4.5, 5.0], "PASS"),
    "fetcher":         ([4.5, 5.0, 4.0, 4.5, 4.5], "FAIL"),
    "iterator":        ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "lens":            ([4.5, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "list":            ([4.5, 4.0, 5.0, 5.0, 5.0], "FAIL"),
    "matcher":         ([5.0, 4.5, 4.5, 5.0, 5.0], "PASS"),
    "option":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "pool":            ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "result":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "scheduler":       ([4.5, 5.0, 5.0, 4.5, 4.5], "PASS"),
    "stream":          ([5.0, 4.5, 5.0, 5.0, 5.0], "PASS"),
    "transformer":     ([4.5, 4.5, 5.0, 4.0, 4.5], "FAIL"),
    "validator":       ([4.5, 5.0, 5.0, 4.5, 4.5], "PASS"),
}
for name, (scores, verdict) in ts_l2.items():
    data[f"ts/L2/{name}"] = entry(scores, verdict)

# --- TypeScript L3 ---
ts_l3 = {
    "api-client":    ([4.0, 4.0, 4.0, 3.5, 4.0], "FAIL"),
    "cache":         ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "middleware":     ([4.5, 5.0, 5.0, 4.5, 5.0], "PASS"),
    "monitor":       ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "pipeline":      ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "queue":         ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "router":        ([4.5, 4.5, 4.5, 5.0, 5.0], "PASS"),
    "state-machine": ([4.5, 4.0, 4.5, 4.0, 4.5], "FAIL"),
    "store":         ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "worker":        ([4.5, 4.5, 5.0, 4.5, 4.5], "PASS"),
}
for name, (scores, verdict) in ts_l3.items():
    data[f"ts/L3/{name}"] = entry(scores, verdict)

# --- Python L0 ---
py_l0 = {
    "identity":  ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "and":       ([5.0, 5.0, 5.0, 4.8, 4.8], "PASS"),
    "apply":     ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "clone":     ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "compare":   ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "compose":   ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "constant":  ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "curry":     ([4.7, 4.8, 5.0, 4.7, 4.5], "PASS"),
    "equals":    ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "flip":      ([5.0, 5.0, 5.0, 4.8, 5.0], "PASS"),
    "is_type":   ([4.8, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "memoize":   ([5.0, 5.0, 5.0, 4.8, 4.8], "PASS"),
    "noop":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "not_":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "nothing":   ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "or_":       ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "pair":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "partial":   ([4.8, 5.0, 5.0, 4.7, 4.7], "PASS"),
    "tap":       ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
}
for name, (scores, verdict) in py_l0.items():
    data[f"py/L0/{name}"] = entry(scores, verdict)

# --- Python L1 ---
py_l1 = {
    "debounce":       ([5.0, 4.8, 5.0, 4.8, 4.5], "PASS"),
    "defer":          ([4.8, 4.8, 4.8, 4.5, 4.5], "PASS"),
    "fallback":       ([5.0, 5.0, 5.0, 4.8, 5.0], "PASS"),
    "filter":         ([4.5, 4.0, 4.5, 3.8, 4.5], "FAIL"),
    "guard":          ([4.8, 4.8, 4.5, 4.5, 4.5], "PASS"),
    "if-then":        ([5.0, 5.0, 5.0, 4.8, 5.0], "PASS"),
    "join":           ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "loop":           ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "map":            ([4.5, 4.0, 4.5, 3.8, 4.5], "FAIL"),
    "memo":           ([4.8, 4.5, 4.5, 4.5, 4.5], "PASS"),
    "merge":          ([4.8, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "pipe":           ([4.8, 4.5, 5.0, 4.3, 4.8], "FAIL"),
    "race":           ([4.8, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "reduce":         ([4.8, 4.5, 5.0, 4.5, 4.7], "PASS"),
    "retry":          ([5.0, 4.5, 4.8, 4.5, 4.5], "PASS"),
    "select-pattern": ([4.8, 4.8, 4.5, 4.5, 4.8], "PASS"),
    "split":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "tap":            ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "throttle":       ([5.0, 4.8, 5.0, 4.8, 4.5], "PASS"),
    "timeout":        ([4.5, 4.5, 4.5, 4.0, 4.5], "FAIL"),
    "try-catch":      ([5.0, 5.0, 5.0, 4.8, 5.0], "PASS"),
}
for name, (scores, verdict) in py_l1.items():
    data[f"py/L1/{name}"] = entry(scores, verdict)

# --- Python L2 ---
py_l2 = {
    "batch":           ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "circuit-breaker": ([5.0, 4.8, 4.8, 4.5, 4.5], "PASS"),
    "emitter":         ([4.8, 4.5, 4.0, 4.2, 4.5], "FAIL"),
    "fetcher":         ([4.5, 4.0, 4.0, 3.8, 4.5], "FAIL"),
    "iterator":        ([5.0, 4.8, 5.0, 4.8, 5.0], "PASS"),
    "lens":            ([5.0, 4.5, 5.0, 4.8, 5.0], "PASS"),
    "list":            ([5.0, 4.5, 5.0, 4.8, 5.0], "PASS"),
    "matcher":         ([4.5, 4.5, 4.5, 4.0, 4.5], "FAIL"),
    "option":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "pool":            ([4.8, 4.5, 4.5, 4.3, 4.5], "FAIL"),
    "result":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "scheduler":       ([4.5, 4.3, 4.5, 4.0, 4.0], "FAIL"),
    "stream":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "transformer":     ([4.8, 4.5, 5.0, 4.3, 4.5], "FAIL"),
    "validator":       ([4.8, 4.8, 5.0, 4.3, 4.8], "FAIL"),
}
for name, (scores, verdict) in py_l2.items():
    data[f"py/L2/{name}"] = entry(scores, verdict)

# --- Python L3 ---
py_l3 = {
    "api-client":    ([4.8, 4.0, 4.5, 4.3, 4.8], "FAIL"),
    "cache":         ([5.0, 5.0, 5.0, 4.8, 5.0], "PASS"),
    "middleware":     ([5.0, 4.8, 5.0, 4.8, 5.0], "PASS"),
    "monitor":       ([4.8, 4.5, 4.8, 4.5, 4.8], "PASS"),
    "pipeline":      ([5.0, 4.8, 4.8, 4.5, 5.0], "PASS"),
    "queue":         ([4.8, 4.3, 5.0, 4.5, 4.8], "FAIL"),
    "router":        ([5.0, 4.8, 4.8, 4.8, 5.0], "PASS"),
    "state-machine": ([5.0, 4.8, 5.0, 4.8, 5.0], "PASS"),
    "store":         ([5.0, 4.8, 4.8, 4.8, 5.0], "PASS"),
    "worker":        ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
}
for name, (scores, verdict) in py_l3.items():
    data[f"py/L3/{name}"] = entry(scores, verdict)

# --- Go L0 ---
go_l0 = {
    "identity":  ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "and":       ([5.0, 5.0, 5.0, 4.8, 4.6], "PASS"),
    "apply":     ([5.0, 5.0, 5.0, 4.8, 4.8], "PASS"),
    "clone":     ([4.7, 4.2, 4.8, 4.5, 4.5], "FAIL"),
    "compare":   ([4.5, 4.6, 4.3, 3.8, 4.0], "FAIL"),
    "compose":   ([5.0, 5.0, 5.0, 4.8, 4.7], "PASS"),
    "constant":  ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "curry":     ([5.0, 5.0, 5.0, 4.7, 4.7], "PASS"),
    "equals":    ([4.8, 4.5, 5.0, 4.5, 4.5], "PASS"),
    "flip":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "is-type":   ([4.8, 4.7, 5.0, 4.5, 4.5], "PASS"),
    "memoize":   ([4.6, 4.3, 4.7, 4.5, 4.3], "FAIL"),
    "noop":      ([5.0, 5.0, 5.0, 5.0, 4.8], "PASS"),
    "not":       ([5.0, 5.0, 5.0, 5.0, 4.7], "PASS"),
    "nothing":   ([5.0, 5.0, 5.0, 4.8, 4.7], "PASS"),
    "or":        ([5.0, 5.0, 5.0, 4.8, 4.6], "PASS"),
    "pair":      ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "partial":   ([5.0, 5.0, 5.0, 4.6, 4.3], "FAIL"),
    "tap":       ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
}
for name, (scores, verdict) in go_l0.items():
    data[f"go/L0/{name}"] = entry(scores, verdict)

# --- Go L1 ---
go_l1 = {
    "debounce":  ([4.7, 4.8, 4.8, 4.6, 4.5], "PASS"),
    "defer":     ([4.8, 4.8, 4.8, 4.7, 4.7], "PASS"),
    "fallback":  ([5.0, 5.0, 4.8, 4.7, 4.7], "PASS"),
    "filter":    ([5.0, 4.8, 5.0, 5.0, 5.0], "PASS"),
    "guard":     ([5.0, 5.0, 5.0, 4.6, 4.5], "PASS"),
    "if-then":   ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "join":      ([5.0, 5.0, 5.0, 4.7, 4.3], "FAIL"),
    "loop":      ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "map":       ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "memo":      ([4.8, 4.7, 5.0, 4.6, 4.7], "PASS"),
    "merge":     ([5.0, 4.7, 4.8, 4.6, 4.6], "PASS"),
    "pipe":      ([5.0, 5.0, 5.0, 4.8, 4.7], "PASS"),
    "race":      ([4.7, 4.8, 4.5, 4.7, 4.6], "PASS"),
    "reduce":    ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "retry":     ([5.0, 4.8, 4.8, 4.7, 4.6], "PASS"),
    "select":    ([5.0, 5.0, 5.0, 4.7, 4.6], "PASS"),
    "split":     ([5.0, 5.0, 5.0, 5.0, 4.8], "PASS"),
    "tap":       ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "throttle":  ([4.7, 4.8, 4.8, 4.6, 4.5], "PASS"),
    "timeout":   ([4.7, 4.7, 4.7, 4.7, 4.5], "PASS"),
    "try-catch": ([5.0, 5.0, 5.0, 4.8, 4.8], "PASS"),
}
for name, (scores, verdict) in go_l1.items():
    data[f"go/L1/{name}"] = entry(scores, verdict)

# --- Go L2 ---
go_l2 = {
    "batch":           ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "circuit-breaker": ([4.8, 4.7, 4.8, 4.7, 4.6], "PASS"),
    "emitter":         ([4.7, 4.6, 4.7, 4.5, 4.6], "PASS"),
    "fetcher":         ([4.8, 4.6, 4.3, 4.5, 4.5], "FAIL"),
    "iterator":        ([5.0, 4.8, 5.0, 4.7, 4.7], "PASS"),
    "lens":            ([5.0, 4.8, 5.0, 4.5, 4.7], "PASS"),
    "list":            ([5.0, 4.6, 5.0, 4.8, 4.8], "PASS"),
    "matcher":         ([5.0, 5.0, 5.0, 4.7, 4.6], "PASS"),
    "option":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "pool":            ([4.8, 4.8, 4.6, 4.8, 4.7], "PASS"),
    "result":          ([5.0, 5.0, 5.0, 5.0, 5.0], "PASS"),
    "scheduler":       ([4.8, 4.8, 4.7, 4.7, 4.6], "PASS"),
    "stream":          ([4.2, 4.5, 4.8, 3.8, 4.0], "FAIL"),
    "transformer":     ([4.8, 4.7, 4.8, 4.6, 4.6], "PASS"),
    "validator":       ([5.0, 5.0, 5.0, 4.8, 4.8], "PASS"),
}
for name, (scores, verdict) in go_l2.items():
    data[f"go/L2/{name}"] = entry(scores, verdict)

# --- Go L3 ---
go_l3 = {
    "api-client":    ([4.8, 4.6, 4.5, 4.5, 4.7], "PASS"),
    "cache":         ([4.9, 4.7, 4.8, 4.7, 4.8], "PASS"),
    "middleware":     ([4.8, 5.0, 5.0, 4.9, 5.0], "PASS"),
    "monitor":       ([4.8, 4.6, 4.8, 4.5, 4.6], "PASS"),
    "pipeline":      ([4.8, 4.7, 4.7, 4.5, 4.7], "PASS"),
    "queue":         ([4.7, 4.6, 4.6, 4.4, 4.5], "FAIL"),
    "router":        ([5.0, 4.7, 4.7, 4.6, 4.8], "PASS"),
    "state-machine": ([5.0, 4.8, 5.0, 4.8, 4.8], "PASS"),
    "store":         ([4.8, 4.6, 4.8, 4.7, 4.8], "PASS"),
    "worker":        ([4.7, 4.7, 4.7, 4.5, 4.7], "PASS"),
}
for name, (scores, verdict) in go_l3.items():
    data[f"go/L3/{name}"] = entry(scores, verdict)

# Write scores.json
scores_path = os.path.join(os.path.dirname(__file__), "scores.json")
with open(scores_path, "w") as f:
    json.dump(data, f, indent=2)
print(f"Wrote {len(data)} entries to {scores_path}")

# --- Generate REPORT.md ---
report_path = os.path.join(os.path.dirname(__file__), "REPORT.md")

lang_names = {"ts": "TypeScript", "py": "Python", "go": "Go"}
langs = ["ts", "py", "go"]
levels = ["L0", "L1", "L2", "L3"]

lines = []
lines.append("# Council Evaluation Report")
lines.append("")
lines.append("## Summary")
lines.append("")

total_pass = sum(1 for v in data.values() if v["verdict"] == "PASS")
total_fail = sum(1 for v in data.values() if v["verdict"] == "FAIL")
total = len(data)
overall_avg = round(sum(v["avg"] for v in data.values()) / total, 2)
lines.append(f"- **Total primitives evaluated:** {total}")
lines.append(f"- **Pass:** {total_pass} ({round(100*total_pass/total,1)}%)")
lines.append(f"- **Fail:** {total_fail} ({round(100*total_fail/total,1)}%)")
lines.append(f"- **Overall average score:** {overall_avg}")
lines.append("")

# Per-language/level summary table
lines.append("## Pass Rates by Language and Level")
lines.append("")
lines.append("| | L0 | L1 | L2 | L3 | Total |")
lines.append("|---|---|---|---|---|---|")
for lang in langs:
    row = [f"**{lang_names[lang]}**"]
    lang_pass = 0
    lang_total = 0
    for level in levels:
        prefix = f"{lang}/{level}/"
        lev_entries = {k: v for k, v in data.items() if k.startswith(prefix)}
        p = sum(1 for v in lev_entries.values() if v["verdict"] == "PASS")
        t = len(lev_entries)
        lang_pass += p
        lang_total += t
        row.append(f"{p}/{t}")
    row.append(f"{lang_pass}/{lang_total} ({round(100*lang_pass/lang_total,1)}%)")
    lines.append("| " + " | ".join(row) + " |")
lines.append("")

# Detailed tables per language/level
for lang in langs:
    for level in levels:
        prefix = f"{lang}/{level}/"
        entries = {k: v for k, v in data.items() if k.startswith(prefix)}
        if not entries:
            continue
        lines.append(f"## {lang_names[lang]} {level}")
        lines.append("")
        lines.append("| Primitive | Correct | Perf | Security | Elegance | Compose | Avg | Verdict |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for key, val in entries.items():
            name = key.split("/")[-1]
            s = val["final"]
            v = val["verdict"]
            mark = "PASS" if v == "PASS" else "**FAIL**"
            lines.append(f"| {name} | {s['correctness']} | {s['performance']} | {s['security']} | {s['elegance']} | {s['composability']} | {val['avg']} | {mark} |")
        lines.append("")

with open(report_path, "w") as f:
    f.write("\n".join(lines))
print(f"Wrote report to {report_path}")
