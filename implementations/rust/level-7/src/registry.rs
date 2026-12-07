//! registry: a primitive with an empty name, a ":" in its name or a level past 10 is refused and
//! changes nothing; the same name and language is replaced in its place; a search gives only live
//! entries that score, best first with ties in catalog order, at most `max`; resolve never gives a
//! deprecated entry; the dependents of a name are exactly the live entries that compose from it
//! (specs/level-7/registry/SPEC.md). Proofs: the `registry` section of
//! `proofs/lean/Uncode/Level7.lean`. This is the model they are about: names, languages and words
//! are numbers, name 0 is the empty name, and names from 90 have a ":".

#[derive(Clone, Debug, PartialEq)]
pub struct Entry {
    pub name: u32,
    pub lang: u32,
    pub level: u32,
    pub deps: Vec<u32>,
    pub words: Vec<u32>,
    pub deprecated: bool,
}

pub fn colon(name: u32) -> bool {
    name >= 90
}

pub fn valid(e: &Entry) -> bool {
    e.name != 0 && !colon(e.name) && e.level <= 10
}

pub fn publish(cat: &mut Vec<Entry>, e: &Entry) {
    if !valid(e) {
        return;
    }
    let live = Entry { deprecated: false, ..e.clone() };
    match cat.iter_mut().find(|x| x.name == e.name && x.lang == e.lang) {
        Some(x) => *x = live,
        None => cat.push(live),
    }
}

pub fn score(q: &[u32], e: &Entry) -> usize {
    q.iter().filter(|w| e.words.contains(w)).count()
}

pub fn find(max: usize, q: &[u32], cat: &[Entry]) -> Vec<Entry> {
    let mut hits: Vec<Entry> = cat.iter().filter(|e| !e.deprecated && score(q, e) > 0).cloned().collect();
    hits.sort_by_key(|e| std::cmp::Reverse(score(q, e))); // stable: ties keep catalog order
    hits.truncate(max);
    hits
}

pub fn resolve(cat: &[Entry], n: u32, lang: Option<u32>) -> Option<&Entry> {
    cat.iter().find(|e| e.name == n && !e.deprecated && lang.is_none_or(|l| e.lang == l))
}

fn dedup(xs: impl Iterator<Item = u32>) -> Vec<u32> {
    let mut out = Vec::new();
    for x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

pub fn dependents(cat: &[Entry], n: u32) -> Vec<u32> {
    dedup(cat.iter().filter(|e| !e.deprecated && e.deps.contains(&n)).map(|e| e.name))
}

pub fn removed(cat: &[Entry], n: u32, new_deps: &[u32]) -> Vec<u32> {
    dedup(cat.iter().filter(|e| e.name == n).flat_map(|e| e.deps.iter().copied()).filter(|d| !new_deps.contains(d)))
}

pub fn breaking(cat: &[Entry], n: u32, new_deps: &[u32]) -> Vec<u32> {
    if removed(cat, n, new_deps).is_empty() {
        Vec::new()
    } else {
        dependents(cat, n)
    }
}

pub fn deprecate(cat: &mut [Entry], n: u32) -> bool {
    let mut found = false;
    for e in cat.iter_mut().filter(|e| e.name == n) {
        e.deprecated = true;
        found = true;
    }
    found
}

#[cfg(test)]
mod tests {
    use super::*;

    fn entry(name: u32, lang: u32, deps: Vec<u32>, words: Vec<u32>) -> Entry {
        Entry { name, lang, level: 1, deps, words, deprecated: false }
    }

    #[test]
    fn a_small_catalog() {
        let mut cat = Vec::new();
        publish(&mut cat, &entry(2, 0, vec![1], vec![7]));
        publish(&mut cat, &entry(1, 0, vec![], vec![7, 8]));
        publish(&mut cat, &entry(95, 0, vec![], vec![7]));
        publish(&mut cat, &Entry { level: 11, ..entry(3, 0, vec![], vec![7]) });
        assert_eq!(cat.len(), 2);
        assert_eq!(dependents(&cat, 1), vec![2]);
        assert_eq!(find(10, &[7, 8], &cat).iter().map(|e| e.name).collect::<Vec<_>>(), vec![1, 2]);
        publish(&mut cat, &entry(1, 0, vec![4], vec![8])); // replaced in its place
        assert_eq!(cat[1].deps, vec![4]);
        assert_eq!(breaking(&cat, 2, &[]), Vec::<u32>::new());
        assert!(deprecate(&mut cat, 2));
        assert_eq!(dependents(&cat, 1), Vec::<u32>::new());
        assert!(resolve(&cat, 2, Some(0)).is_none());
    }

    #[test]
    fn the_rules_hold_on_many_catalogs() {
        for seed in 0..4000u32 {
            let mut cat: Vec<Entry> = Vec::new();
            for k in 0..(seed % 9) {
                let x = seed.wrapping_mul(31).wrapping_add(k * 17);
                let name = [0, 1, 2, 3, 4, 95][(x % 6) as usize];
                let e = Entry { name, lang: x % 2, level: x % 9, deps: (0..x % 3).map(|j| 1 + (x + j) % 4).collect(),
                    words: (0..x % 4).map(|j| (x / 3 + j) % 5).collect(), deprecated: false };
                let before = cat.clone();
                publish(&mut cat, &e);
                if !valid(&e) {
                    assert_eq!(cat, before); // registry_invalid_changes_nothing
                } else {
                    // registry_published_is_in
                    assert!(cat.iter().any(|y| y.name == e.name && y.lang == e.lang && !y.deprecated));
                }
                if (x / 7).is_multiple_of(4) {
                    let n = 1 + x % 4;
                    let had = cat.iter().any(|e| e.name == n);
                    // registry_deprecate
                    assert_eq!(deprecate(&mut cat, n), had);
                    assert!(cat.iter().all(|e| e.name != n || e.deprecated));
                }
            }
            let q: Vec<u32> = (0..seed % 4).map(|j| (seed + j) % 5).collect();
            let max = [1, 2, 3, 10][(seed % 4) as usize];
            let found = find(max, &q, &cat);
            // registry_find_skips_deprecated and registry_find_ranked
            assert!(found.len() <= max);
            assert!(found.iter().all(|e| !e.deprecated && score(&q, e) > 0 && cat.contains(e)));
            assert!(found.windows(2).all(|w| score(&q, &w[0]) >= score(&q, &w[1])));
            for n in 1..5 {
                for lang in [None, Some(0), Some(1)] {
                    // registry_resolve_is_live
                    if let Some(e) = resolve(&cat, n, lang) {
                        assert!(e.name == n && !e.deprecated && lang.is_none_or(|l| e.lang == l));
                    }
                }
                // registry_dependents_exact
                for d in 0..5 {
                    let is = dependents(&cat, n).contains(&d);
                    assert_eq!(is, cat.iter().any(|e| e.name == d && !e.deprecated && e.deps.contains(&n)));
                }
                // registry_breaking_reaches_the_dependents
                let nd = [n % 3];
                if removed(&cat, n, &nd).is_empty() {
                    assert!(breaking(&cat, n, &nd).is_empty());
                } else {
                    assert_eq!(breaking(&cat, n, &nd), dependents(&cat, n));
                }
            }
        }
    }
}
