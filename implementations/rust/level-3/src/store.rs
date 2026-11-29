//! store: one state, with undo and redo (specs/level-3/store/SPEC.md).
//! Proofs: the `store` section of `proofs/lean/Uncode/Level3.lean`. This is the history they are
//! about: the states the store has been in, oldest first, and where it is in them. A set forgets
//! what could be redone and, past the limit, the oldest state. Subscribers are outside it.

#[derive(Clone, Debug, PartialEq)]
pub struct History {
    pub cap: usize,
    pub past: Vec<u32>,
    pub idx: usize,
}

impl History {
    pub fn new(cap: usize, init: u32) -> Self {
        History { cap, past: vec![init], idx: 0 }
    }

    pub fn state(&self) -> u32 {
        self.past[self.idx]
    }

    pub fn set(&mut self, v: u32) {
        self.past.truncate(self.idx + 1);
        self.past.push(v);
        if self.past.len() > self.cap {
            let excess = self.past.len() - self.cap;
            self.past.drain(..excess);
        }
        self.idx = self.past.len() - 1;
    }

    /// Whether it moved.
    pub fn undo(&mut self) -> bool {
        if self.idx > 0 {
            self.idx -= 1;
            true
        } else {
            false
        }
    }

    /// Whether it moved.
    pub fn redo(&mut self) -> bool {
        if self.idx + 1 < self.past.len() {
            self.idx += 1;
            true
        } else {
            false
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Every run of up to 7 sets, undos and redos, for limits 1 to 4.
    #[test]
    fn the_rules_hold_for_every_short_run() {
        for cap in 1..=4usize {
            for code in 0..3u32.pow(7) {
                let mut h = History::new(cap, 100);
                for i in 0..7u32 {
                    match code / 3u32.pow(i) % 3 {
                        0 => {
                            let before = h.clone();
                            h.set(i);
                            assert_eq!(h.state(), i); // store_set_is_the_state
                            let mut r = h.clone();
                            assert!(!r.redo()); // store_set_forgets_the_redo
                            if cap >= 2 {
                                let mut u = h.clone();
                                u.undo();
                                assert_eq!(u.state(), before.state()); // store_undo_after_set
                            }
                        }
                        1 => {
                            let before = h.clone();
                            if h.undo() {
                                let mut r = h.clone();
                                r.redo();
                                assert_eq!(r, before); // store_redo_takes_back_undo
                            }
                        }
                        _ => {
                            h.redo();
                        }
                    }
                    assert!(h.idx < h.past.len() && h.past.len() <= cap); // store_stays_sound
                }
            }
        }
    }
}
