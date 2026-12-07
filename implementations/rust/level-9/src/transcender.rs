//! transcender: a relationship is kept when both its ends are concepts; a concept builds on the
//! ends of its kept builds-on relationships; the layers are made in rounds, a round taking the
//! concepts all of whose builds-on are in a layer already, and what is left has no layer; a
//! concept maps to the registered primitive it shares most words with, the first registered among
//! equals, when that share is above nothing and at least the strictness, and the mappings come
//! most similar first (specs/level-9/transcender/SPEC.md). Proofs: the `transcender` section of
//! `proofs/lean/Uncode/Level9.lean`. This is the model they are about: concepts, words and
//! primitives are numbers, a similarity is a fraction, and the strictness is `sn / sd`.

#[derive(Clone, Debug, PartialEq)]
pub struct Prim {
    pub name: u32,
    pub level: u32,
    pub toks: Vec<u32>,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Mapping {
    pub concept: u32,
    pub prim: Prim,
    pub sim: (u64, u64),
}

/// The relationships whose two ends are concepts.
pub fn keep(cs: &[u32], rels: &[(u32, u32)]) -> Vec<(u32, u32)> {
    rels.iter().copied().filter(|r| cs.contains(&r.0) && cs.contains(&r.1)).collect()
}

/// A list without its repeats, the first of each kept.
pub fn dedup(xs: &[u32]) -> Vec<u32> {
    let mut out = Vec::new();
    for &x in xs {
        if !out.contains(&x) {
            out.push(x);
        }
    }
    out
}

/// What `c` builds on: the ends of the relationships that start at it, each once.
pub fn deps(rels: &[(u32, u32)], c: u32) -> Vec<u32> {
    dedup(&rels.iter().filter(|r| r.0 == c).map(|r| r.1).collect::<Vec<_>>())
}

/// The layers, the lowest first, of the concepts `cs` (each given once).
pub fn layers(rels: &[(u32, u32)], cs: &[u32]) -> Vec<Vec<u32>> {
    let mut placed: Vec<u32> = Vec::new();
    let mut rest: Vec<u32> = cs.to_vec();
    let mut out = Vec::new();
    loop {
        let ready: Vec<u32> = rest.iter().copied().filter(|&c| deps(rels, c).iter().all(|d| placed.contains(d))).collect();
        if ready.is_empty() {
            return out;
        }
        rest.retain(|c| !ready.contains(c));
        placed.extend(&ready);
        out.push(ready);
    }
}

/// The layer `c` is in, when it is in one.
pub fn layer_of(ls: &[Vec<u32>], c: u32) -> Option<usize> {
    ls.iter().position(|l| l.contains(&c))
}

/// The concepts that have no layer.
pub fn unlayered(rels: &[(u32, u32)], cs: &[u32]) -> Vec<u32> {
    let ls = layers(rels, cs);
    cs.iter().copied().filter(|&c| layer_of(&ls, c).is_none()).collect()
}

/// The similarity of two lists of words, as a fraction; 0 over 1 when there is no word at all.
pub fn sim(c: &[u32], p: &[u32]) -> (u64, u64) {
    let (c, p) = (dedup(c), dedup(p));
    let shared = c.iter().filter(|w| p.contains(w)).count() as u64;
    let total = (c.len() + p.len()) as u64 - shared;
    if total == 0 {
        (0, 1)
    } else {
        (shared, total)
    }
}

/// Whether the fraction `x` is more than the fraction `y`.
pub fn more(x: (u64, u64), y: (u64, u64)) -> bool {
    y.0 * x.1 < x.0 * y.1
}

/// Whether a similarity is enough: above nothing and at least `sn / sd`.
pub fn bar(sn: u64, sd: u64, x: (u64, u64)) -> bool {
    0 < x.0 && sn * x.1 <= x.0 * sd
}

/// The primitive most similar to the words `c`, the first registered among equals.
pub fn best<'a>(c: &[u32], prims: &'a [Prim]) -> Option<&'a Prim> {
    let mut found: Option<&Prim> = None;
    for p in prims {
        match found {
            Some(q) if !more(sim(c, &p.toks), sim(c, &q.toks)) => {}
            _ => found = Some(p),
        }
    }
    found
}

/// The mappings of the concepts (each an id and its words), most similar first, equals in the
/// order of the concepts.
pub fn mappings(sn: u64, sd: u64, prims: &[Prim], cs: &[(u32, Vec<u32>)]) -> Vec<Mapping> {
    let mut out: Vec<Mapping> = Vec::new();
    for (id, toks) in cs {
        if let Some(p) = best(toks, prims) {
            let s = sim(toks, &p.toks);
            if bar(sn, sd, s) {
                out.push(Mapping { concept: *id, prim: p.clone(), sim: s });
            }
        }
    }
    out.sort_by(|a, b| (b.sim.0 * a.sim.1).cmp(&(a.sim.0 * b.sim.1))); // stable, most similar first
    out
}

/// The concepts no mapping was found for.
pub fn unmapped(sn: u64, sd: u64, prims: &[Prim], cs: &[(u32, Vec<u32>)]) -> Vec<u32> {
    let ms = mappings(sn, sd, prims, cs);
    cs.iter().map(|c| c.0).filter(|id| !ms.iter().any(|m| m.concept == *id)).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn prim(name: u32, level: u32, toks: Vec<u32>) -> Prim {
        Prim { name, level, toks }
    }

    #[test]
    fn the_cooking_domain() {
        // 1 menu, 2 braise, 3 sauce, 4 knife-cut, 5 heat, 6 ingredient; 7 and 8 build on each other, 9 on 7
        let cs = [1, 2, 3, 4, 5, 6, 7, 8, 9];
        let given = [(4, 6), (3, 5), (3, 6), (3, 5), (2, 3), (2, 4), (1, 2), (1, 5), (7, 8), (8, 7), (9, 7), (9, 5), (1, 40), (41, 5)];
        let rels = keep(&cs, &given);
        assert_eq!(rels.len(), given.len() - 2);
        assert_eq!(deps(&rels, 3), vec![5, 6]);
        assert_eq!(layers(&rels, &cs), vec![vec![5, 6], vec![3, 4], vec![2], vec![1]]);
        assert_eq!(unlayered(&rels, &cs), vec![7, 8, 9]);
    }

    #[test]
    fn the_mappings_of_a_small_case() {
        let prims = [prim(1, 3, vec![10, 11, 12]), prim(2, 5, vec![10]), prim(3, 6, vec![10, 10])];
        let cs = [(1, vec![12, 13]), (2, vec![10]), (3, vec![99]), (4, vec![10, 11])];
        let ms = mappings(1, 5, &prims, &cs);
        // 2 maps to the first of the two primitives that are just its word; 4 shares 2 of 3 with the first
        assert_eq!(ms.iter().map(|m| (m.concept, m.prim.name, m.sim)).collect::<Vec<_>>(), vec![(2, 2, (1, 1)), (4, 1, (2, 3)), (1, 1, (1, 4))]);
        assert_eq!(unmapped(1, 5, &prims, &cs), vec![3]);
        assert_eq!(mappings(1, 2, &prims, &cs).len(), 2);
        assert!(mappings(0, 1, &[], &cs).is_empty());
    }

    fn rng(seed: &mut u64) -> u64 {
        *seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        *seed >> 33
    }

    #[test]
    fn the_layer_rules_hold_on_many_domains() {
        let mut all_layered = 0;
        for case in 0..6000u64 {
            let mut s = case + 1;
            let n = (rng(&mut s) % 9) as u32;
            let cs: Vec<u32> = (1..=n).collect();
            let ordered = rng(&mut s) & 1 == 0; // no circle: a concept builds only on smaller ones
            let given: Vec<(u32, u32)> = (0..rng(&mut s) % 14)
                .map(|_| ((rng(&mut s) % (n as u64 + 2)) as u32, (rng(&mut s) % (n as u64 + 2)) as u32))
                .filter(|&(a, b)| !ordered || a > b)
                .collect();
            let rels = keep(&cs, &given);
            // transcender_kept_exact
            for r in &given {
                assert_eq!(rels.contains(r), cs.contains(&r.0) && cs.contains(&r.1));
            }
            assert!(rels.iter().all(|r| given.contains(r)));
            let ls = layers(&rels, &cs);
            let left = unlayered(&rels, &cs);
            for &c in &cs {
                let d = deps(&rels, c);
                // transcender_builds_on_exact, transcender_builds_on_once, transcender_builds_on_known
                for x in 0..n + 2 {
                    assert_eq!(d.contains(&x), rels.contains(&(c, x)));
                }
                assert_eq!(dedup(&d), d);
                assert!(d.iter().all(|x| cs.contains(x)));
                // transcender_layered_or_not, transcender_layered_once
                assert_eq!(ls.iter().flatten().filter(|&&x| x == c).count() + left.iter().filter(|&&x| x == c).count(), 1);
                match layer_of(&ls, c) {
                    Some(i) => {
                        // transcender_builds_on_lower
                        assert!(d.iter().all(|&x| matches!(layer_of(&ls, x), Some(j) if j < i)));
                        // transcender_layer_zero_only, transcender_layer_is_tight
                        if i == 0 {
                            assert!(d.is_empty());
                        } else {
                            assert!(d.iter().any(|&x| layer_of(&ls, x) == Some(i - 1)));
                        }
                        // transcender_self_has_no_layer, transcender_pair_has_no_layer
                        assert!(!d.contains(&c));
                        assert!(d.iter().all(|&x| !deps(&rels, x).contains(&c)));
                    }
                    None => {
                        // transcender_unlayered_is_stuck
                        assert!(d.iter().any(|x| left.contains(x)));
                    }
                }
                // transcender_layer_zero
                if d.is_empty() {
                    assert_eq!(layer_of(&ls, c), Some(0));
                }
                // transcender_above_unlayered_has_no_layer
                if d.iter().any(|x| left.contains(x)) {
                    assert!(left.contains(&c));
                }
            }
            // transcender_no_empty_layer, transcender_layers_hold_concepts
            assert!(ls.iter().all(|l| !l.is_empty() && l.iter().all(|c| cs.contains(c))));
            // transcender_ranked_all_layered
            if ordered {
                assert!(left.is_empty());
                all_layered += 1;
            }
        }
        assert!(all_layered > 1000);
    }

    #[test]
    fn the_mapping_rules_hold_on_many_cases() {
        let mut mapped = 0;
        for case in 0..6000u64 {
            let mut s = case + 77;
            let words = |s: &mut u64| -> Vec<u32> { (0..rng(s) % 5).map(|_| (rng(s) % 6) as u32).collect() };
            let prims: Vec<Prim> = (0..rng(&mut s) % 6).map(|k| prim(k as u32, (rng(&mut s) % 9) as u32, words(&mut s))).collect();
            let cs: Vec<(u32, Vec<u32>)> = (0..rng(&mut s) % 7).map(|k| (k as u32, words(&mut s))).collect();
            let (sn, sd) = [(0, 1), (1, 10), (1, 4), (3, 10), (1, 3), (1, 2), (2, 3), (1, 1)][(rng(&mut s) % 8) as usize];
            let ms = mappings(sn, sd, &prims, &cs);
            mapped += ms.len();
            for m in &ms {
                let toks = &cs.iter().find(|c| c.0 == m.concept).expect("a mapping is for a concept that was given").1;
                // transcender_mapping_is_best
                assert!(prims.contains(&m.prim));
                assert_eq!(m.sim, sim(toks, &m.prim.toks));
                assert!(bar(sn, sd, m.sim));
                assert!(prims.iter().all(|q| !more(sim(toks, &q.toks), m.sim)));
                // the first registered among equals (not proved; the comparison covers it)
                let first = prims.iter().find(|q| !more(m.sim, sim(toks, &q.toks))).unwrap();
                assert_eq!(first, &m.prim);
            }
            for (id, toks) in &cs {
                // transcender_mapped_exact, transcender_one_mapping_per_concept, transcender_unmapped_exact
                let enough = prims.iter().any(|p| bar(sn, sd, sim(toks, &p.toks)));
                assert_eq!(ms.iter().filter(|m| m.concept == *id).count(), usize::from(enough));
                assert_eq!(unmapped(sn, sd, &prims, &cs).contains(id), !enough);
                for p in &prims {
                    // transcender_similarity_bounded, transcender_nothing_shared
                    let x = sim(toks, &p.toks);
                    assert!(x.0 <= x.1 && 0 < x.1);
                    assert_eq!(x.0 == 0, toks.iter().all(|w| !p.toks.contains(w)));
                }
            }
            // transcender_mappings_ranked
            assert!(ms.windows(2).all(|w| !more(w[1].sim, w[0].sim)));
            // transcender_no_primitive_no_mapping
            assert!(mappings(sn, sd, &[], &cs).is_empty());
        }
        assert!(mapped > 2000);
    }
}
