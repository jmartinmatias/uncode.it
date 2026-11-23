//! memo: remember the answers of a function (specs/level-1/memo/SPEC.md;
//! proofs: `memo_answer_is_f`, `memo_keeps_cache_honest`, `evict_keeps_cache_honest`).
//! The cache belongs to one `Memo` value. With a size limit, the entry used longest ago goes first.

use std::collections::HashMap;
use std::hash::Hash;

pub struct Memo<A, B, F: FnMut(&A) -> B> {
    f: F,
    cache: HashMap<A, (B, u64)>,
    clock: u64,
    max_size: Option<usize>,
}

impl<A: Eq + Hash + Clone, B: Clone, F: FnMut(&A) -> B> Memo<A, B, F> {
    /// No size limit: the caller owns the cache's lifetime.
    pub fn new(f: F) -> Self {
        Memo { f, cache: HashMap::new(), clock: 0, max_size: None }
    }

    /// At most `max_size` answers are kept (at least one).
    pub fn with_max_size(f: F, max_size: usize) -> Self {
        Memo { f, cache: HashMap::new(), clock: 0, max_size: Some(max_size.max(1)) }
    }

    /// The answer for `input`: from the cache when it is there, otherwise computed and remembered.
    pub fn call(&mut self, input: &A) -> B {
        self.clock += 1;
        if let Some(entry) = self.cache.get_mut(input) {
            entry.1 = self.clock;
            return entry.0.clone();
        }
        let answer = (self.f)(input);
        if let Some(limit) = self.max_size {
            while self.cache.len() >= limit {
                let oldest = self.cache.iter().min_by_key(|(_, v)| v.1).map(|(k, _)| k.clone());
                match oldest {
                    Some(k) => self.cache.remove(&k),
                    None => break,
                };
            }
        }
        self.cache.insert(input.clone(), (answer.clone(), self.clock));
        answer
    }

    pub fn len(&self) -> usize {
        self.cache.len()
    }

    pub fn is_empty(&self) -> bool {
        self.cache.is_empty()
    }

    pub fn contains(&self, input: &A) -> bool {
        self.cache.contains_key(input)
    }

    pub fn clear(&mut self) {
        self.cache.clear();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;

    #[test]
    fn the_function_runs_once_per_input() {
        let calls = Cell::new(0);
        let mut m = Memo::new(|x: &i64| { calls.set(calls.get() + 1); x * x });
        assert_eq!((m.call(&4), m.call(&4), m.call(&5)), (16, 16, 25));
        assert_eq!(calls.get(), 2);
    }

    #[test]
    fn the_memoized_answer_is_always_the_functions_answer() {
        let f = |x: &i64| x * 3 + 1;
        let mut m = Memo::with_max_size(f, 3);
        for x in [1, 2, 3, 1, 4, 5, 2, 1, 9, 9, 3] {
            assert_eq!(m.call(&x), f(&x));
            assert!(m.len() <= 3);
        }
    }

    #[test]
    fn the_entry_used_longest_ago_is_dropped_first() {
        let mut m = Memo::with_max_size(|x: &i32| *x, 2);
        m.call(&1);
        m.call(&2);
        m.call(&1); // 1 is now the fresher one
        m.call(&3); // 2 goes
        assert!(m.contains(&1) && m.contains(&3) && !m.contains(&2));
    }

    #[test]
    fn clear_forgets_and_caches_are_separate() {
        let calls = Cell::new(0);
        let mut a = Memo::new(|x: &i32| { calls.set(calls.get() + 1); *x });
        let mut b = Memo::new(|x: &i32| *x + 100);
        a.call(&1);
        a.clear();
        a.call(&1);
        assert_eq!(calls.get(), 2);
        assert_eq!(b.call(&1), 101);
        assert!(a.len() == 1 && b.len() == 1);
    }
}
