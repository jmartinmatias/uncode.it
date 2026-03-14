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

function tokenize(text: string): string[] {
  return text.toLowerCase().split(/[\s\-_,.:;]+/).filter(t => t.length > 0)
}

function matchScore(tokens: string[], entry: PrimitiveMetadata): number {
  let score = 0
  const haystack = [
    entry.name,
    entry.description,
    ...entry.tags,
    ...entry.composesFrom,
  ].join(' ').toLowerCase()

  for (const token of tokens) {
    if (haystack.includes(token)) score++
  }

  return score
}

function copyEntry(entry: RegistryEntry): RegistryEntry {
  return { ...entry, primitive: { ...entry.primitive }, dependents: [...entry.dependents] }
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
      for (const h of handlers) h(data)
    }
  }

  function invalidateCache(): void {
    searchCache.clear()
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
      if (primitive.level < 0 || primitive.level > 7) {
        throw new Error('Primitive level must be between 0 and 7')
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

      catalog.set(key, entry)
      invalidateCache()

      // Update dependents: for each composesFrom, add this primitive as dependent
      for (const dep of primitive.composesFrom) {
        // Search across all langs for the dependency
        for (const [, existing] of catalog) {
          if (existing.primitive.name === dep && !existing.dependents.includes(primitive.name)) {
            existing.dependents.push(primitive.name)
          }
        }
      }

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

      const tokens = tokenize(query)
      const scored: Array<{ entry: RegistryEntry; score: number }> = []

      for (const entry of catalog.values()) {
        if (entry.deprecated) continue
        const score = matchScore(tokens, entry.primitive)
        if (score > 0) {
          scored.push({ entry, score })
        }
      }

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
      const deps = new Set<string>()
      for (const entry of catalog.values()) {
        if (entry.primitive.name === name) {
          for (const d of entry.dependents) {
            deps.add(d)
          }
        }
      }
      return Array.from(deps)
    },

    checkBreaking(name: string, newComposesFrom: string[]): BreakingChange[] {
      const changes: BreakingChange[] = []
      const deps = instance.dependents(name)

      if (deps.length > 0) {
        // Check if composition interface changed
        for (const entry of catalog.values()) {
          if (entry.primitive.name === name) {
            const removed = entry.primitive.composesFrom.filter(c => !newComposesFrom.includes(c))
            if (removed.length > 0) {
              for (const dep of deps) {
                changes.push({
                  primitive: name,
                  dependent: dep,
                  reason: `Removed composition dependencies: ${removed.join(', ')}`,
                })
              }
            }
          }
        }
      }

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
        emit('primitive:deprecated', { name })
      }
      return found
    },

    status(): RegistryStatus {
      let total = 0
      let totalDeps = 0
      let deprecated = 0

      for (const entry of catalog.values()) {
        total++
        totalDeps += entry.dependents.length
        if (entry.deprecated) deprecated++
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
      handlers.push(fn as (data: unknown) => void)
      return () => {
        const idx = handlers.indexOf(fn as (data: unknown) => void)
        if (idx !== -1) handlers.splice(idx, 1)
      }
    },
  }

  return instance
}
