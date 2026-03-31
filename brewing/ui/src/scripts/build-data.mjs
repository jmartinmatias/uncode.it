#!/usr/bin/env node
/**
 * build-data.mjs — Parse brewing markdown files into JSON for the static UI.
 * Run: node src/scripts/build-data.mjs
 * Output: src/data/*.json
 */

import { readFileSync, writeFileSync, readdirSync, existsSync } from "fs";
import { join, resolve, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const UI_DIR = resolve(__dirname, "../..");
const BREWING_DIR = resolve(UI_DIR, "..");
const INNOVATION_DIR = join(BREWING_DIR, "innovation");
const SPECS_DIR = join(BREWING_DIR, "specs");
const LOGS_DIR = join(INNOVATION_DIR, "logs");
const OPERATORS_DIR = join(INNOVATION_DIR, "operators");
const NOVELTY_MAP_PATH = join(INNOVATION_DIR, "NOVELTY_MAP.md");
const DATA_DIR = join(UI_DIR, "src/data");

// ---------------------------------------------------------------------------
// Frontmatter parser
// ---------------------------------------------------------------------------

function parseFrontmatter(text) {
  const m = text.match(/^---\n([\s\S]*?)\n---/);
  if (!m) return {};
  const result = {};
  for (const line of m[1].split("\n")) {
    const colon = line.indexOf(":");
    if (colon === -1) continue;
    const key = line.slice(0, colon).trim();
    const val = line.slice(colon + 1).trim();
    result[key] = val;
  }
  return result;
}

function stripFrontmatter(text) {
  return text.replace(/^---\n[\s\S]*?\n---\n?/, "").trim();
}

function getTitle(text) {
  const m = stripFrontmatter(text).match(/^#\s+(.+)$/m);
  return m ? m[1].trim() : "";
}

// ---------------------------------------------------------------------------
// Recursively find files
// ---------------------------------------------------------------------------

function rglob(dir, pattern) {
  const results = [];
  if (!existsSync(dir)) return results;
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) results.push(...rglob(full, pattern));
    else if (pattern.test(entry.name)) results.push(full);
  }
  return results;
}

// ---------------------------------------------------------------------------
// Parse derivation logs
// ---------------------------------------------------------------------------

function parseLogs() {
  const logs = [];
  for (const path of rglob(LOGS_DIR, /\.md$/)) {
    if (path.endsWith("TEMPLATE.md")) continue;
    const text = readFileSync(path, "utf8");
    const fm = parseFrontmatter(text);
    if (!fm.id) continue;

    // Extract hypothesis text (first paragraph under ## Hypothesis)
    const hypoMatch = text.match(/## Hypothesis\n+([\s\S]*?)(?=\n##|\n---|\Z)/);
    const hypoText = hypoMatch
      ? hypoMatch[1].replace(/\*\*/g, "").trim().slice(0, 200)
      : "";

    // Extract mechanism line
    const mechMatch = text.match(/\*\*Mechanism:\*\*\s*(.+)/);
    const mechanism = mechMatch ? mechMatch[1].replace(/\*/g, "").trim() : "";

    // Extract sensory overall score at packaging (day 0)
    const sensoryMatch = text.match(/Overall\s*\|\s*([\d.]+)\s*\|/);
    const sensoryScore = sensoryMatch ? parseFloat(sensoryMatch[1]) : null;

    // Parse amendment_proposals JSON from frontmatter (stored as single-line JSON string)
    let amendmentProposals = null;
    if (fm.amendment_proposals) {
      try { amendmentProposals = JSON.parse(fm.amendment_proposals); } catch (_) {}
    }

    // Parse structured criteria [{text, axis}] — may be JSON or absent
    let criteria = null;
    if (fm.criteria) {
      try { criteria = JSON.parse(fm.criteria); } catch (_) {}
    }

    // Parse criteria outcomes [{index, met}]
    let criteriaOutcomes = null;
    if (fm.criteria_outcomes) {
      try { criteriaOutcomes = JSON.parse(fm.criteria_outcomes); } catch (_) {}
    }

    logs.push({
      id: fm.id,
      date: fm.date || "",
      brewer: fm.brewer || "house",
      layer: parseInt(fm.layer) || 1,
      operator: fm.operator || "",
      base_spec: fm.base_spec || "",
      prior_log: fm.prior_log || "null",
      status: fm.status || "hypothesis",
      title: getTitle(text),
      mechanism,
      hypothesis_preview: hypoText,
      sensory_score: sensoryScore,
      failure_mode: fm.failure_mode || null,
      success_criteria: fm.success_criteria || null,
      evidence_for: fm.evidence_for || null,
      amendment_proposals: amendmentProposals,
      criteria,
      criteria_outcomes: criteriaOutcomes,
      criteria_outcomes_date: fm.criteria_outcomes_date || null,
      path: path.replace(BREWING_DIR + "/", ""),
    });
  }
  return logs.sort((a, b) => a.date.localeCompare(b.date));
}

// ---------------------------------------------------------------------------
// Parse spec library
// ---------------------------------------------------------------------------

const LEVEL_LABELS = {
  L0: "Atoms",
  L1: "Operations",
  L2: "Structures",
  L3: "Techniques",
  L4: "Patterns",
  L5: "Families",
  L6: "Systems",
  L7: "Traditions",
  L8: "Evolutions",
  L9: "Philosophies",
};

function parseSpecs() {
  const specs = [];
  for (const path of rglob(SPECS_DIR, /spec\.md$/)) {
    const text = readFileSync(path, "utf8");
    const fm = parseFrontmatter(text);
    if (!fm.level) continue;

    // Extract slug from path: specs/level-3/co2-purging/spec.md → co2-purging
    const parts = path.split("/");
    const slug = parts[parts.length - 2];
    const levelDir = parts[parts.length - 3];

    // Extract Role paragraph (first non-empty paragraph after ## Role)
    const roleMatch = text.match(/## Role\n+([\s\S]*?)(?=\n##|\n---)/);
    const rolePreview = roleMatch
      ? roleMatch[1].trim().split("\n\n")[0].slice(0, 200)
      : "";

    specs.push({
      slug,
      level: fm.level,
      level_label: LEVEL_LABELS[fm.level] || fm.level,
      level_num: parseInt(fm.level.replace("L", "")) || 0,
      type: fm.type || "",
      uncode_analog: fm.uncode_analog || "",
      reviewed: fm.reviewed || "",
      title: getTitle(text),
      role_preview: rolePreview,
      path: path.replace(BREWING_DIR + "/", ""),
    });
  }
  return specs.sort((a, b) => a.level_num - b.level_num || a.slug.localeCompare(b.slug));
}

// ---------------------------------------------------------------------------
// Parse operator files
// ---------------------------------------------------------------------------

const LAYER_DIRS = {
  1: OPERATORS_DIR,
  2: join(OPERATORS_DIR, "encounter"),
  3: join(OPERATORS_DIR, "institution"),
  4: join(OPERATORS_DIR, "meta"),
};

const LAYER_LABELS = {
  1: "Product",
  2: "Encounter",
  3: "Institution",
  4: "Meta",
};

function parseOperators() {
  const operators = [];
  for (const [layerStr, dir] of Object.entries(LAYER_DIRS)) {
    const layer = parseInt(layerStr);
    if (!existsSync(dir)) continue;
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      if (!entry.name.endsWith(".md")) continue;
      if (["SELECTION_GUIDE.md"].includes(entry.name)) continue;
      if (entry.name.startsWith("_")) continue;
      const path = join(dir, entry.name);
      const text = readFileSync(path, "utf8");
      const fm = parseFrontmatter(text);
      if (fm.type !== "operator") continue;

      // Extract "What It Does" first paragraph
      const whatMatch = text.match(/## What It Does\n+([\s\S]*?)(?=\n##)/);
      const whatPreview = whatMatch
        ? whatMatch[1].trim().split("\n\n")[0].slice(0, 180)
        : "";

      // Extract composes-with list
      const composesMatch = text.match(/## Composes With\n+([\s\S]*?)(?=\n##|\Z)/);
      const composesText = composesMatch ? composesMatch[1] : "";
      const composesWith = [...composesText.matchAll(/\*\*(\w+)\*\*/g)].map(
        (m) => m[1]
      );

      operators.push({
        name: fm.symbol
          ? `${entry.name.replace(".md", "")} ${fm.symbol}`
          : entry.name.replace(".md", ""),
        slug: entry.name.replace(".md", ""),
        symbol: fm.symbol || "",
        arity: parseInt(fm.arity) || 0,
        layer,
        layer_label: LAYER_LABELS[layer],
        type: fm.type,
        what_preview: whatPreview,
        composes_with: composesWith,
        path: path.replace(BREWING_DIR + "/", ""),
      });
    }
  }
  return operators.sort((a, b) => a.layer - b.layer || a.slug.localeCompare(b.slug));
}

// ---------------------------------------------------------------------------
// Parse novelty map
// ---------------------------------------------------------------------------

function parseNoveltyMap() {
  if (!existsSync(NOVELTY_MAP_PATH)) return { cells: [], operators: [], specs: [] };

  const text = readFileSync(NOVELTY_MAP_PATH, "utf8");
  const cells = [];
  const operators = new Set();
  const specs = new Set();

  // Parse all markdown tables in the file
  // Table rows: | Spec | op1 | op2 | ...
  let currentTable = null;
  let headers = [];

  for (const line of text.split("\n")) {
    if (!line.startsWith("|")) {
      currentTable = null;
      headers = [];
      continue;
    }
    if (line.match(/^\|[-| ]+\|$/)) continue; // separator row

    const cells_raw = line
      .split("|")
      .slice(1, -1)
      .map((c) => c.trim());

    if (headers.length === 0) {
      headers = cells_raw;
      currentTable = headers;
    } else {
      const specLabel = cells_raw[0];
      if (!specLabel || specLabel.startsWith("---")) continue;
      const specSlug = specLabel
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .replace(/(^-|-$)/g, "");
      specs.add(specSlug);

      for (let i = 1; i < Math.min(headers.length, cells_raw.length); i++) {
        const opSlug = headers[i]
          .toLowerCase()
          .replace(/[^a-z0-9]+/g, "-")
          .replace(/(^-|-$)/g, "");
        if (!opSlug) continue;
        operators.add(opSlug);

        const val = cells_raw[i] || "";
        let status = "open";
        if (/explored/i.test(val)) status = "explored";
        else if (/partial/i.test(val)) status = "partial";
        else if (/—|open|\?/.test(val)) status = "open";

        cells.push({
          spec: specSlug,
          spec_label: specLabel,
          operator: opSlug,
          operator_label: headers[i],
          status,
          value: val,
        });
      }
    }
  }

  return {
    cells,
    operators: [...operators],
    specs: [...specs],
  };
}

// ---------------------------------------------------------------------------
// Build philosophy axes from L9 specs
// ---------------------------------------------------------------------------

function parsePhilosophies(specs) {
  return specs
    .filter((s) => s.level === "L9")
    .map((s) => ({
      slug: s.slug,
      title: s.title,
      analog: s.uncode_analog,
      role_preview: s.role_preview,
    }));
}

// ---------------------------------------------------------------------------
// Parse heatmap proposals
// ---------------------------------------------------------------------------

function parseProposals() {
  const proposalsPath = join(INNOVATION_DIR, "proposals.json");
  if (!existsSync(proposalsPath)) return [];
  try {
    return JSON.parse(readFileSync(proposalsPath, "utf8"));
  } catch (_) {
    return [];
  }
}

// ---------------------------------------------------------------------------
// Write output
// ---------------------------------------------------------------------------

function write(name, data) {
  const path = join(DATA_DIR, `${name}.json`);
  writeFileSync(path, JSON.stringify(data, null, 2));
  console.log(`  wrote ${path.replace(UI_DIR + "/", "")} (${JSON.stringify(data).length} bytes)`);
}

console.log("Building brewing UI data...");

const logs = parseLogs();
const specs = parseSpecs();
const operators = parseOperators();
const novelty = parseNoveltyMap();
const philosophies = parsePhilosophies(specs);
const proposals = parseProposals();

// ── Link logs to novelty cells ─────────────────────────────────────────────
// Build slug→symbol map (log.operator is slug; cell.operator_label is symbol)
const slugToSymbol = {};
for (const op of operators) {
  slugToSymbol[op.slug] = op.symbol || op.slug;
  // also allow direct slug match (when symbol === slug, e.g. "fix", "add")
}

// Index cells by (operator_label, spec_label)
const cellByOpSpec = {};
for (const cell of novelty.cells) {
  cell.log_ids = [];
  const key = `${cell.operator_label}||${cell.spec_label}`;
  cellByOpSpec[key] = cell;
}

// For each log, find matching cells and push log.id
for (const log of logs) {
  const opLabel = slugToSymbol[log.operator] || log.operator;
  const specSlugs = (log.base_spec || "").split(",").map(s => s.trim().split("/")[0]);
  for (const specSlug of specSlugs) {
    const key = `${opLabel}||${specSlug}`;
    if (cellByOpSpec[key] && !cellByOpSpec[key].log_ids.includes(log.id)) {
      cellByOpSpec[key].log_ids.push(log.id);
    }
  }
}

// Pipeline summary: counts per status
const pipeline = {
  hypothesis: logs.filter((l) => l.status === "hypothesis").length,
  brewed: logs.filter((l) => l.status === "brewed").length,
  assessed: logs.filter((l) => l.status === "assessed").length,
  confirmed: logs.filter((l) => l.status === "confirmed").length,
  closed: logs.filter((l) => l.status === "closed").length,
  abandoned: logs.filter((l) => l.status === "abandoned").length,
};

write("logs", logs);
write("specs", specs);
write("operators", operators);
write("novelty", novelty);
write("philosophies", philosophies);
write("pipeline", pipeline);
write("proposals", proposals);

console.log(
  `Done: ${logs.length} logs, ${specs.length} specs, ${operators.length} operators, ${novelty.cells.length} novelty cells`
);
