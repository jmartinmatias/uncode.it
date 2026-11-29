//! governor: a change to a primitive reaches exactly what a path along "is composed from by"
//! reaches; the cascade within a depth is each primitive so reached in 1 to depth steps, other than
//! the changed one, with the fewest steps; a deeper look loses nothing
//! (specs/level-8/governor/SPEC.md, cascadeDepth). Proofs: the `governor` section of
//! `proofs/lean/Uncode/Level8.lean`. This is the model they are about: names are numbers.

pub struct Prim {
    pub name: u32,
    pub deps: Vec<u32>,
}

/// Breadth first, a step at a time: each name once, at its fewest steps, by distance then name.
pub fn cascade(g: &[Prim], root: u32, depth: usize) -> Vec<(u32, usize)> {
    let mut seen = vec![root];
    let mut frontier = vec![root];
    let mut out = Vec::new();
    for d in 1..=depth {
        let mut next = Vec::new();
        for &x in &frontier {
            for p in g.iter().filter(|p| p.deps.contains(&x)) {
                if !seen.contains(&p.name) {
                    seen.push(p.name);
                    next.push(p.name);
                    out.push((p.name, d));
                }
            }
        }
        frontier = next;
    }
    out.sort_by_key(|&(n, d)| (d, n));
    out
}

/// Whether a path of exactly `k` steps reaches `m` (GvReach in Lean), by brute force.
pub fn reach(g: &[Prim], root: u32, k: usize, m: u32) -> bool {
    if k == 0 {
        return m == root;
    }
    g.iter().filter(|p| p.name == m).any(|p| p.deps.iter().any(|&x| reach(g, root, k - 1, x)))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_case_of_the_lean_runner() {
        let g = vec![
            Prim { name: 1, deps: vec![] },
            Prim { name: 2, deps: vec![1] },
            Prim { name: 3, deps: vec![2, 1] },
            Prim { name: 4, deps: vec![3] },
            Prim { name: 1, deps: vec![4] },
        ];
        assert_eq!(cascade(&g, 1, 2), vec![(2, 1), (3, 1), (4, 2)]);
        assert_eq!(cascade(&g, 4, 2), vec![(1, 1), (2, 2), (3, 2)]);
    }

    #[test]
    fn the_rules_hold_on_many_graphs() {
        for seed in 0..3000u64 {
            let x = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let g: Vec<Prim> = (0..(x % 9))
                .map(|k| {
                    let y = x >> (k * 5 % 50);
                    Prim { name: (y % 8) as u32, deps: (0..(y / 8 % 4)).map(|j| ((y / 32 + j * 3) % 9) as u32).collect() }
                })
                .collect();
            let root = (x / 7 % 9) as u32;
            let depth = (x / 63 % 5) as usize;
            let c = cascade(&g, root, depth);
            for m in 0..9 {
                // governor_cascade_exact (with governor_root_not_affected: m = root is never in)
                let best = (1..=depth).find(|&d| reach(&g, root, d, m) && m != root && !(0..d).any(|j| reach(&g, root, j, m)));
                let got = c.iter().find(|&&(n, _)| n == m).map(|&(_, d)| d);
                assert_eq!(got, best, "seed {seed}, m {m}");
            }
            // governor_cascade_monotone
            let deeper = cascade(&g, root, depth + 2);
            assert!(c.iter().all(|e| deeper.contains(e)));
        }
    }
}
