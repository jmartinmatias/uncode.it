#!/usr/bin/env python3
"""The catalog's data put into the level 7 registry brick, to see what fits (7 Dec 2026).

Run from anywhere:  python3 -B examples/catalog-on-registry/catalog_on_registry.py
It publishes every brick of the library into a registry (name, level, family as a tag, the
spec's purpose, what its TypeScript code imports), then asks the registry what the catalog
needs and compares the answers with what the catalog generator works out by itself.
Exit 1 when something that fitted on 7 Dec 2026 no longer does. README.md has the findings.
"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "implementations", "python"))
from bricks import brick  # noqa: E402

_spec = importlib.util.spec_from_file_location("build_catalog", os.path.join(ROOT, "scripts", "build_catalog.py"))
catalog = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(catalog)
reg = brick(7, "registry")


def main():
    bricks = catalog.bricks()
    known = set(bricks)
    with open(os.path.join(ROOT, "catalog", "data", "families.json"), encoding="utf-8") as fh:
        family_of = {name: family for family, names in json.load(fh).items() for name in names}
    builds = {b: catalog.imports(b[0], b[1], known) for b in bricks}
    used = {b: [o[1] for o in bricks if b in builds[o]] for b in bricks}

    registry = reg.registry(reg.RegistryConfig(max_results=10))
    refused = []
    for level, name in bricks:
        purpose = catalog.first_paragraph(catalog.sections(catalog.read(f"specs/level-{level}/{name}/SPEC.md")).get("Purpose", ""))
        try:
            registry.publish(reg.PrimitiveMetadata(name=name, level=level, lang="spec", tags=[family_of[name]],
                                                   description=purpose, composes_from=[o[1] for o in builds[(level, name)]]))
        except ValueError as error:
            refused.append((level, name, str(error)))
    held = [b for b in bricks if b[0] <= 7]

    problems = []
    print(f"published: {len(registry.list())} of {len(bricks)} bricks")
    print(f"refused:   {len(refused)}, all for one reason: {sorted({r[2].split(',')[0] for r in refused})}")
    if sorted((r[0], r[1]) for r in refused) != [b for b in bricks if b[0] > 7]:
        problems.append("the bricks refused are not exactly those above level 7")

    # 1. lineage: "what is built on this brick" must be what the generator reads from the imports
    differ = [b[1] for b in held if registry.dependents(b[1]) != [n for n in used[b] if (min(lv for lv, nm in bricks if nm == n)) <= 7]]
    print(f"lineage:   dependents() agrees with the imports for {len(held) - len(differ)} of {len(held)} bricks, in the same order")
    if differ:
        problems.append("dependents() differs from the imports for: " + ", ".join(differ))
    edges = sum(len(builds[b]) for b in held)
    print(f"status:    {registry.status().total_dependencies} dependencies; the imports give {edges}")
    if registry.status().total_dependencies != edges:
        problems.append("status().total_dependencies is not the number of imports")

    # 2. something the catalog could not say before: who is affected when a brick drops a dependency
    hit = [c.dependent for c in registry.check_breaking("chain", [])]
    print(f"breaking:  if chain dropped hash, the registry names {len(hit)} bricks: {', '.join(hit)}")
    if hit != used[(1, "chain")]:
        problems.append("check_breaking(chain) does not name chain's dependents")

    # 3. search, on questions a reader of the catalog would ask
    print("search:")
    for query in ("audit trail", "retry", "approval", "approve", "rate limit", "state machine", "log that survives a crash", "undo"):
        print(f"  {query!r:28} {', '.join(e.primitive.name for e in registry.find(query)) or '(nothing)'}")
    if [e.primitive.name for e in registry.find("approval")] != ["gate"] or registry.find("approve"):
        problems.append("the search for 'approval' and 'approve' no longer answers as on 7 Dec 2026; update README.md")

    for line in problems:
        print("DIFFERENT " + line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
