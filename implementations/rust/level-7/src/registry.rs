//! registry: a primitive with an empty name, a ":" in its name or a level past 10 is refused and
//! changes nothing; the same name and language is replaced in its place; a search gives only live
//! entries that score, best first with ties in catalog order, at most `max`; resolve never gives a
//! deprecated entry; the dependents of a name are exactly the live entries that compose from it
//! (specs/level-7/registry/SPEC.md). Proofs: the `registry` section of
//! `proofs/lean/Uncode/Level7.lean`. This is the model they are about: names, languages and words
//! are numbers, name 0 is the empty name, and names from 90 to 99 have a ":".
//!
//! The search (7 Dec 2026): a word's characters are its decimal digits, and two words match when
//! they are equal or have the same first five characters. A query word weighs the number of live
//! entries divided by the number of live entries it matches (whole division), and counts twice for
//! an entry whose name it matches. Until then the score was the number of query words among the
//! entry's words.

#[derive(Clone, Debug, PartialEq)]
pub struct Entry {
    pub name: u32,
    pub lang: u32,
    pub level: u32,
    pub deps: Vec<u32>,
    pub words: Vec<u32>,
    pub name_words: Vec<u32>,
    pub deprecated: bool,
}

pub fn colon(name: u32) -> bool {
    (90..100).contains(&name)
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

/// The first five characters of a word of five or more (its decimal digits).
fn first_five(mut w: u32) -> Option<u32> {
    if w < 10_000 {
        return None;
    }
    while w >= 100_000 {
        w /= 10;
    }
    Some(w)
}

/// Equal words, or the same first five characters. A shorter word matches whole words only.
pub fn matches(a: u32, b: u32) -> bool {
    a == b || (first_five(a).is_some() && first_five(a) == first_five(b))
}

pub fn hits(words: &[u32], w: u32) -> bool {
    words.iter().any(|x| matches(w, *x))
}

fn live(cat: &[Entry]) -> impl Iterator<Item = &Entry> {
    cat.iter().filter(|e| !e.deprecated)
}

/// How many live entries the word matches.
pub fn df(cat: &[Entry], w: u32) -> usize {
    live(cat).filter(|e| hits(&e.words, w)).count()
}

/// A rare word weighs more; a word that matches nothing weighs nothing.
pub fn weight(cat: &[Entry], w: u32) -> usize {
    live(cat).count().checked_div(df(cat, w)).unwrap_or(0)
}

/// The sum, over the distinct query words that match the entry, of the weight, twice for the name.
pub fn score(cat: &[Entry], q: &[u32], e: &Entry) -> usize {
    dedup(q.iter().copied())
        .into_iter()
        .filter(|w| hits(&e.words, *w))
        .map(|w| weight(cat, w) * if hits(&e.name_words, w) { 2 } else { 1 })
        .sum()
}

pub fn find(max: usize, q: &[u32], cat: &[Entry]) -> Vec<Entry> {
    let mut hits: Vec<(usize, &Entry)> = live(cat).map(|e| (score(cat, q, e), e)).filter(|(s, _)| *s > 0).collect();
    hits.sort_by_key(|(s, _)| std::cmp::Reverse(*s)); // stable: ties keep catalog order
    hits.into_iter().take(max).map(|(_, e)| e.clone()).collect()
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
        Entry { name, lang, level: 1, deps, words, name_words: vec![name], deprecated: false }
    }

    const POOL: [u32; 8] = [1, 2, 7, 70, 12345, 123456, 123461, 1234];

    #[test]
    fn the_search_takes_the_start_of_a_word_rare_words_and_the_name() {
        let e = |n: u32, ws: &[u32]| entry(n, 0, vec![], [&[n], ws].concat());
        let cat = vec![e(1, &[1234561, 7]), e(2, &[1234599, 7]), e(3, &[1234, 7, 40]), e(40, &[8])];
        let names = |q: &[u32]| find(10, q, &cat).iter().map(|e| e.name).collect::<Vec<_>>();
        assert_eq!(names(&[1234588]), vec![1, 2]); // the same first five characters
        assert_eq!(names(&[12345]), vec![1, 2]);
        assert_eq!(names(&[12]), Vec::<u32>::new()); // a short word matches whole words only
        assert_eq!(names(&[1234]), vec![3]);
        assert_eq!(names(&[7, 8]), vec![40, 1, 2, 3]); // 8 is in one entry of four, 7 in three
        assert_eq!(names(&[7, 7, 8, 99]), vec![40, 1, 2, 3]); // a word twice counts once; 99 matches nothing
        assert_eq!(names(&[40]), vec![40, 3]); // the name before the word of a description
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
                    words: (0..x % 4).map(|j| POOL[((x / 3 + j * 3) % 8) as usize]).collect(), name_words: vec![name], deprecated: false };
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
            let q: Vec<u32> = (0..seed % 4).map(|j| POOL[((seed + j * 5) % 8) as usize]).collect();
            let max = [1, 2, 3, 10][(seed % 4) as usize];
            let found = find(max, &q, &cat);
            // registry_find_skips_deprecated and registry_find_ranked
            assert!(found.len() <= max);
            assert!(found.iter().all(|e| !e.deprecated && score(&cat, &q, e) > 0 && cat.contains(e)));
            assert!(found.windows(2).all(|w| score(&cat, &q, &w[0]) >= score(&cat, &q, &w[1])));
            // registry_find_ties_in_publishing_order
            let pos = |e: &Entry| cat.iter().position(|x| x == e).expect("in the catalog");
            assert!(found.windows(2).all(|w| score(&cat, &q, &w[0]) != score(&cat, &q, &w[1]) || pos(&w[0]) < pos(&w[1])));
            for e in &cat {
                // registry_own_word_scores
                if !e.deprecated && q.iter().any(|w| e.words.contains(w)) {
                    assert!(score(&cat, &q, e) > 0);
                }
                // registry_name_match_scores_at_least
                let plain = Entry { name_words: Vec::new(), ..e.clone() };
                assert!(score(&cat, &q, &plain) <= score(&cat, &q, e));
                // registry_unmatched_word_changes_no_score
                for w in POOL {
                    if df(&cat, w) == 0 {
                        let mut q2 = q.clone();
                        q2.insert(q.len() / 2, w);
                        assert_eq!(score(&cat, &q2, e), score(&cat, &q, e));
                    }
                }
            }
            // registry_equal_words_match, registry_match_symmetric, registry_short_word_matches_whole_words
            for a in POOL.into_iter().chain([seed, seed * 7919]) {
                assert!(matches(a, a));
                for b in POOL.into_iter().chain([seed / 10, seed + 1]) {
                    assert_eq!(matches(a, b), matches(b, a));
                    if a < 10_000 {
                        assert_eq!(matches(a, b), a == b);
                    }
                }
            }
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
