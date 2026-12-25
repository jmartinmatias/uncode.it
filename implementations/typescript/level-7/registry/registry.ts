/**
 * registry --- Level 7 Primitive
 *
 * Semantic primitive marketplace. Stores locked primitives with
 * composition graphs and metadata. Supports semantic search,
 * lineage tracking, and breaking change detection.
 *
 * Composes from:
 *   - Level-5 web-service        (registry API surface)
 *   - Level-4 data-pipeline      (indexing and ingestion)
 *   - Level-3 store              (primitive catalog)
 *   - Level-3 cache              (search result caching)
 *   - Level-2 matcher            (semantic matching)
 */

// ---- Types ----------------------------------------------------------------

export interface PrimitiveMetadata {
  name: string
  level: number
  lang: string
  version: number
  composesFrom: string[]
  tags: string[]
  description: string
  code?: string
  score?: number
  lockedAt?: number
}

export interface RegistryEntry {
  primitive: PrimitiveMetadata
  dependents: string[]
  deprecated: boolean
}

export interface BreakingChange {
  primitive: string
  dependent: string
  reason: string
}

export interface RegistryStatus {
  totalPrimitives: number
  totalDependencies: number
  deprecated: number
}

export interface RegistryEventMap {
  'primitive:published': { name: string; level: number; lang: string }
  'primitive:deprecated': { name: string }
  'search:hit': { query: string; results: number }
  'search:miss': { query: string }
  'breaking:detected': { primitive: string; affectedCount: number }
}

type RegistryEventName = keyof RegistryEventMap
type Unsubscribe = () => void

export interface Registry {
  publish(primitive: PrimitiveMetadata): RegistryEntry
  find(query: string): RegistryEntry[]
  resolve(name: string, lang?: string): RegistryEntry | null
  dependents(name: string): string[]
  checkBreaking(name: string, newComposesFrom: string[]): BreakingChange[]
  deprecate(name: string): boolean
  status(): RegistryStatus
  list(): RegistryEntry[]
  on<E extends RegistryEventName>(event: E, fn: (data: RegistryEventMap[E]) => void): Unsubscribe
}

export interface RegistryConfig {
  /** Maximum search results. Default 10. */
  maxResults?: number
}

// ---- Helpers --------------------------------------------------------------

function entryKey(name: string, lang: string): string {
  return `${lang}:${name}`
}

/** The words of a text, in lower case: runs of letters and digits (with the marks that belong to a
 * letter, such as an accent written apart), cut at every other character. (6 Dec 2026: the cut was
 * at white space and `- _ , . : ;` only, so "email" was not a word of "(email, url)" nor "key" of
 * "Key/value"; Go cut at the space character alone, so the three disagreed on a description with a
 * newline or a tab in it.) */
function tokenize(text: string): string[] {
  return text.toLowerCase().split(/[^\p{L}\p{M}\p{N}]+/u).filter(t => t.length > 0)
}

const PREFIX = 5

/** The first five characters of a word of five or more (code points, not UTF-16 units); null for a shorter one. */
function firstFive(word: string): string | null {
  const chars = Array.from(word)
  return chars.length >= PREFIX ? chars.slice(0, PREFIX).join('') : null
}

/** A query word matches an entry word when they are equal, or when their first five characters are
 * the same (7 Dec 2026: "approve" finds "approval", "valid" finds "validator"). A word of fewer than
 * five characters matches whole words only ("id" does not match "identity"). Until 7 Dec 2026:
 * equal words only. */
function matches(a: string, b: string): boolean {
  if (a === b) return true
  const start = firstFive(a)
  return start !== null && start === firstFive(b)
}

function hits(words: string[], token: string): boolean {
  return words.some((w) => matches(token, w))
}

/** The score of each live entry, in the order given: the sum, over the distinct query words that
 * match one of its words, of the word's weight, twice when the word matches a word of its name. The
 * weight of a word is the number of live entries divided by the number of live entries it matches
 * (whole division), so a rare word weighs more and a word that matches nothing weighs nothing.
 * (Until 7 Dec 2026 the score was the number of query words among the entry's words: "that" weighed
 * as much as "crash", and a name as much as a word of a description.) */
function scoresOf(tokens: string[], live: PrimitiveMetadata[]): number[] {
  const words = live.map((e) => [...new Set(tokenize([e.name, e.description, ...e.tags, ...e.composesFrom].join(' ')))])
  const nameWords = live.map((e) => tokenize(e.name))
  const scores = live.map(() => 0)
  for (const token of new Set(tokens)) {
    const hit: number[] = []
    for (let i = 0; i < live.length; i++) if (hits(words[i], token)) hit.push(i)
    if (hit.length === 0) continue
    const weight = Math.floor(live.length / hit.length)
    for (const i of hit) scores[i] += weight * (hits(nameWords[i], token) ? 2 : 1)
  }
  return scores
}

// ---- Implementation -------------------------------------------------------

export function registry(config: RegistryConfig = {}): Registry {
  const { maxResults = 10 } = config

  const catalog = new Map<string, RegistryEntry>()
  const searchCache = new Map<string, RegistryEntry[]>()
  const eventHandlers = new Map<string, Array<(data: unknown) => void>>()

  function emit<E extends RegistryEventName>(event: E, data: RegistryEventMap[E]): void {
    const handlers = eventHandlers.get(event)
    if (handlers) {
      // A listener that throws does not stop the others or the call that emitted, as in the emitter
      // (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make the
      // next one skipped. Until 29 Nov 2026 the error came out of the call that emitted.
      for (const h of [...handlers]) {
        try { Promise.resolve(h(data)).catch(() => {}) } catch { /* dropped, as the emitter does without onError, an async listener's error too */ }
      }
    }
  }

  // A publish or a deprecate changes the number of live entries and the entries a word matches, so
  // the weight of every word: every cached search is stale, not only those that named the entry.
  function invalidateCache(): void {
    searchCache.clear()
  }

  // The rules proved in Lean (Level7.lean, `registry_*`). Until 29 Nov 2026: a primitive was a
  // dependent only of the entries already published, and republishing an entry lost its dependents;
  // deprecate left the search cache as it was, so a search could give a deprecated entry; the copies
  // shared their lists with the catalog, so changing a returned entry's composesFrom changed it.

  /** The live entries that compose from `name`, in catalog order, each name once. */
  function dependentsOf(name: string): string[] {
    const out: string[] = []
    for (const entry of catalog.values()) {
      if (!entry.deprecated && entry.primitive.composesFrom.includes(name) && !out.includes(entry.primitive.name)) {
        out.push(entry.primitive.name)
      }
    }
    return out
  }

  function copyEntry(entry: RegistryEntry): RegistryEntry {
    return {
      primitive: { ...entry.primitive, composesFrom: [...entry.primitive.composesFrom], tags: [...entry.primitive.tags] },
      dependents: dependentsOf(entry.primitive.name),
      deprecated: entry.deprecated,
    }
  }

  const instance: Registry = {
    publish(primitive: PrimitiveMetadata): RegistryEntry {
      // Input validation
      if (!primitive.name || primitive.name.length === 0) {
        throw new Error('Primitive name must be non-empty')
      }
      if (primitive.name.includes(':')) {
        throw new Error('Primitive name must not contain ":"')
      }
      if (primitive.level < 0 || primitive.level > 10) {
        throw new Error('Primitive level must be between 0 and 10')
      }

      const key = entryKey(primitive.name, primitive.lang)
      const entry: RegistryEntry = {
        primitive: {
          ...primitive,
          composesFrom: [...primitive.composesFrom],
          tags: [...primitive.tags],
          lockedAt: Date.now(),
        },
        dependents: [],
        deprecated: false,
      }

      catalog.set(key, entry) // the same name and language keeps its place in the catalog
      invalidateCache()

      emit('primitive:published', { name: primitive.name, level: primitive.level, lang: primitive.lang })
      return copyEntry(entry)
    },

    find(query: string): RegistryEntry[] {
      // Limit query length
      if (query.length > 1000) {
        query = query.slice(0, 1000)
      }

      // Check cache
      const cached = searchCache.get(query)
      if (cached) {
        emit('search:hit', { query, results: cached.length })
        return cached.map(copyEntry)
      }

      const live = [...catalog.values()].filter((entry) => !entry.deprecated)
      const scores = scoresOf(tokenize(query), live.map((entry) => entry.primitive))
      const scored = live.map((entry, i) => ({ entry, score: scores[i] })).filter((x) => x.score > 0)

      scored.sort((a, b) => b.score - a.score)
      const results = scored.slice(0, maxResults).map(s => s.entry)

      searchCache.set(query, results)
      if (searchCache.size > 1000) {
        searchCache.clear()
      }

      if (results.length > 0) {
        emit('search:hit', { query, results: results.length })
      } else {
        emit('search:miss', { query })
      }

      return results.map(copyEntry)
    },

    resolve(name: string, lang?: string): RegistryEntry | null {
      if (lang) {
        const entry = catalog.get(entryKey(name, lang))
        return entry && !entry.deprecated ? copyEntry(entry) : null
      }

      // Search across all langs, return first non-deprecated
      for (const entry of catalog.values()) {
        if (entry.primitive.name === name && !entry.deprecated) {
          return copyEntry(entry)
        }
      }
      return null
    },

    dependents(name: string): string[] {
      return dependentsOf(name)
    },

    checkBreaking(name: string, newComposesFrom: string[]): BreakingChange[] {
      // One change for each dependent, when something name composes from would be removed
      // (until 29 Nov 2026 one for each dependent and each language of name).
      const removed: string[] = []
      for (const entry of catalog.values()) {
        if (entry.primitive.name === name) {
          for (const c of entry.primitive.composesFrom) {
            if (!newComposesFrom.includes(c) && !removed.includes(c)) removed.push(c)
          }
        }
      }
      const changes: BreakingChange[] = removed.length === 0 ? [] : dependentsOf(name).map((dep) => ({
        primitive: name,
        dependent: dep,
        reason: `Removed composition dependencies: ${removed.join(', ')}`,
      }))

      if (changes.length > 0) {
        emit('breaking:detected', { primitive: name, affectedCount: changes.length })
      }

      return changes
    },

    deprecate(name: string): boolean {
      let found = false
      for (const entry of catalog.values()) {
        if (entry.primitive.name === name) {
          entry.deprecated = true
          found = true
        }
      }
      if (found) {
        invalidateCache()
        emit('primitive:deprecated', { name })
      }
      return found
    },

    status(): RegistryStatus {
      let total = 0
      let totalDeps = 0
      let deprecated = 0

      // The dependencies of the live entries, each once per entry.
      for (const entry of catalog.values()) {
        total++
        if (entry.deprecated) deprecated++
        else totalDeps += new Set(entry.primitive.composesFrom).size
      }

      return { totalPrimitives: total, totalDependencies: totalDeps, deprecated }
    },

    list(): RegistryEntry[] {
      const results: RegistryEntry[] = []
      for (const entry of catalog.values()) {
        if (!entry.deprecated) {
          results.push(copyEntry(entry))
        }
      }
      return results
    },

    on<E extends RegistryEventName>(event: E, fn: (data: RegistryEventMap[E]) => void): Unsubscribe {
      if (!eventHandlers.has(event)) {
        eventHandlers.set(event, [])
      }
      const handlers = eventHandlers.get(event)!
      // Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
      const entry = (data: unknown) => (fn as (data: unknown) => void)(data)
      handlers.push(entry)
      return () => {
        const idx = handlers.indexOf(entry)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },
  }

  return instance
}
