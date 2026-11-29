//! cache: remember with expiry, and forget the least recently used (specs/level-3/cache/SPEC.md).
//! Proofs: the `cache` section of `proofs/lean/Uncode/Level3.lean`. This is the model they are
//! about: entries kept least recently used first, time a number given with every operation, an
//! entry good while `now <= exp`. `has` is not a use; `delete` says whether the key was there.

#[derive(Clone, Debug, PartialEq)]
pub struct Entry {
    pub key: u32,
    pub value: u32,
    pub exp: Option<u32>,
}

fn live(now: u32, e: &Entry) -> bool {
    e.exp.map_or(true, |u| now <= u)
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct Cache {
    pub cap: usize,
    pub entries: Vec<Entry>,
}

impl Cache {
    pub fn new(cap: usize) -> Self {
        Cache { cap, entries: Vec::new() }
    }

    fn take(&mut self, k: u32) -> Option<Entry> {
        let i = self.entries.iter().position(|e| e.key == k)?;
        Some(self.entries.remove(i))
    }

    pub fn get(&mut self, now: u32, k: u32) -> Option<u32> {
        let e = self.take(k)?;
        if live(now, &e) {
            let v = e.value;
            self.entries.push(e);
            Some(v)
        } else {
            None
        }
    }

    pub fn set(&mut self, k: u32, value: u32, exp: Option<u32>) {
        let was = self.take(k).is_some();
        self.entries.push(Entry { key: k, value, exp });
        if !was && self.entries.len() > self.cap {
            self.entries.remove(0);
        }
    }

    pub fn has(&mut self, now: u32, k: u32) -> bool {
        match self.entries.iter().position(|e| e.key == k) {
            None => false,
            Some(i) if live(now, &self.entries[i]) => true,
            Some(i) => {
                self.entries.remove(i);
                false
            }
        }
    }

    pub fn delete(&mut self, k: u32) -> bool {
        self.take(k).is_some()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Every run of up to 6 operations on keys 0..3, at times going forward, for sizes 1 to 3.
    #[test]
    fn the_rules_hold_for_every_short_run() {
        for cap in 1..=3usize {
            for code in 0..6u32.pow(6) {
                let mut c = Cache::new(cap);
                for i in 0..6u32 {
                    let x = code / 6u32.pow(i) % 6;
                    let k = (x + i) % 3;
                    match x {
                        0 | 1 => {
                            let exp = if x == 0 { None } else { Some(i + 1) };
                            c.set(k, i, exp);
                            // cache_get_after_set
                            assert_eq!(c.clone().get(i, k), Some(i));
                        }
                        2 | 3 => {
                            let before = c.clone();
                            if let Some(v) = c.get(i, k) {
                                // cache_expired_is_never_given
                                let e = before.entries.iter().find(|e| e.key == k).unwrap();
                                assert!(live(i, e) && e.value == v);
                            }
                        }
                        4 => {
                            c.has(i, k);
                        }
                        _ => {
                            c.delete(k);
                            assert_eq!(c.clone().get(i, k), None); // cache_deleted_misses
                        }
                    }
                    assert!(c.entries.len() <= cap); // cache_never_over_the_limit
                    let mut keys: Vec<u32> = c.entries.iter().map(|e| e.key).collect();
                    keys.sort();
                    keys.dedup();
                    assert_eq!(keys.len(), c.entries.len()); // cache_keys_are_unique
                }
            }
        }
    }
}
