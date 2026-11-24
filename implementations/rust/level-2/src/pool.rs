//! pool: a fixed number of resources, shared (specs/level-2/pool/SPEC.md).
//! Proofs: the `pool` section of `proofs/lean/Uncode/Level2.lean`. They are about a model;
//! this code is that model holding real resources, and is tested against the rules.
//!
//! The pool owns at most `size` resources. Whoever asks gets an idle one, or a new one while
//! there is room, or a place in line. A resource given back goes to the first in line, or
//! back to idle. Nothing here blocks: waiting is a place in the line, and the caller decides
//! how to wait. A resource is moved out to its holder and moved back on release, so giving
//! the same one back twice cannot be written: ownership rules it out.

use std::collections::VecDeque;

/// What asking gives.
#[derive(Debug, PartialEq)]
pub enum Asked<T> {
    /// A resource, at once.
    Got(T),
    /// The pool is full: the asker has joined the end of the line.
    Wait,
}

/// A pool of resources of type `T`, with waiters named by `W`.
pub struct Pool<T, W> {
    size: usize,
    make: Box<dyn FnMut() -> T>,
    idle: Vec<T>,
    in_use: usize,
    waiting: VecDeque<W>,
    made: usize,
}

impl<T, W: PartialEq> Pool<T, W> {
    /// A pool of at most `size` resources (a size below 1 counts as 1), made on demand by `make`.
    pub fn new(size: usize, make: impl FnMut() -> T + 'static) -> Self {
        Pool { size: size.max(1), make: Box::new(make), idle: Vec::new(), in_use: 0, waiting: VecDeque::new(), made: 0 }
    }

    /// `who` asks for a resource.
    pub fn acquire(&mut self, who: W) -> Asked<T> {
        if let Some(resource) = self.idle.pop() {
            self.in_use += 1;
            return Asked::Got(resource);
        }
        if self.idle.len() + self.in_use < self.size {
            self.in_use += 1;
            self.made += 1;
            return Asked::Got((self.make)());
        }
        self.waiting.push_back(who);
        Asked::Wait
    }

    /// A resource is given back. If someone is waiting, it goes straight to the first in
    /// line and is returned with their name; otherwise it lies idle.
    /// Giving back when nothing is out is refused: the resource is handed back as `Err`.
    pub fn release(&mut self, resource: T) -> Result<Option<(W, T)>, T> {
        if self.in_use == 0 {
            return Err(resource);
        }
        match self.waiting.pop_front() {
            Some(who) => Ok(Some((who, resource))),
            None => {
                self.in_use -= 1;
                self.idle.push(resource);
                Ok(None)
            }
        }
    }

    /// `who` gives up waiting. Everyone else keeps their place.
    pub fn give_up(&mut self, who: &W) {
        if let Some(at) = self.waiting.iter().position(|w| w == who) {
            self.waiting.remove(at);
        }
    }

    /// Resources lying idle, handed out, people in line, and resources ever made.
    pub fn counts(&self) -> (usize, usize, usize, usize) {
        (self.idle.len(), self.in_use, self.waiting.len(), self.made)
    }

    /// What must always hold: never more than `size` resources, and nobody waits while one is idle or there is room.
    pub fn sound(&self) -> bool {
        self.idle.len() + self.in_use <= self.size && (self.waiting.is_empty() || (self.idle.is_empty() && self.in_use == self.size))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;
    use std::rc::Rc;

    fn numbered(size: usize) -> Pool<u32, &'static str> {
        let n = Rc::new(Cell::new(0));
        Pool::new(size, move || {
            n.set(n.get() + 1);
            n.get()
        })
    }

    #[test]
    fn an_idle_resource_is_reused_and_none_is_made() {
        let mut p = numbered(3);
        let Asked::Got(a) = p.acquire("x") else { panic!() };
        assert_eq!(p.release(a), Ok(None));
        assert_eq!(p.acquire("y"), Asked::Got(1));
        assert_eq!(p.counts(), (0, 1, 0, 1));
    }

    #[test]
    fn a_full_pool_makes_nothing_more_and_the_asker_waits() {
        let mut p = numbered(2);
        assert_eq!(p.acquire("a"), Asked::Got(1));
        assert_eq!(p.acquire("b"), Asked::Got(2));
        assert_eq!(p.acquire("c"), Asked::Wait);
        assert_eq!(p.acquire("d"), Asked::Wait);
        assert_eq!(p.counts(), (0, 2, 2, 2));
    }

    #[test]
    fn a_resource_given_back_goes_to_the_first_in_line() {
        let mut p = numbered(1);
        let Asked::Got(r) = p.acquire("a") else { panic!() };
        p.acquire("b");
        p.acquire("c");
        assert_eq!(p.release(r), Ok(Some(("b", 1))));
        assert_eq!(p.release(1), Ok(Some(("c", 1))));
        assert_eq!(p.release(1), Ok(None));
        assert_eq!(p.counts(), (1, 0, 0, 1));
    }

    #[test]
    fn giving_back_when_nothing_is_out_is_refused() {
        let mut p = numbered(2);
        assert_eq!(p.release(99), Err(99));
        assert_eq!(p.counts(), (0, 0, 0, 0));
    }

    #[test]
    fn whoever_gives_up_leaves_the_line_and_the_rest_keep_their_order() {
        let mut p = numbered(1);
        let Asked::Got(r) = p.acquire("holder") else { panic!() };
        for w in ["a", "b", "c"] {
            p.acquire(w);
        }
        p.give_up(&"b");
        assert_eq!(p.release(r), Ok(Some(("a", 1))));
        assert_eq!(p.release(1), Ok(Some(("c", 1))));
    }

    #[test]
    fn it_stays_sound_through_every_short_history() {
        // Every history of 9 steps (ask, give back, give up), for sizes 1 to 3.
        for size in 1..=3usize {
            for code in 0..3u32.pow(9) {
                let mut p: Pool<u32, u32> = Pool::new(size, || 0);
                let mut held: Vec<u32> = Vec::new();
                let mut c = code;
                for step in 0..9u32 {
                    match c % 3 {
                        0 => {
                            if let Asked::Got(r) = p.acquire(step) {
                                held.push(r);
                            }
                        }
                        1 => {
                            if let Some(r) = held.pop() {
                                if let Ok(Some((_, passed_on))) = p.release(r) {
                                    held.push(passed_on);
                                }
                            } else {
                                assert_eq!(p.release(7), Err(7));
                            }
                        }
                        _ => p.give_up(&step.saturating_sub(1)),
                    }
                    c /= 3;
                    assert!(p.sound(), "size {size}, history {code}, step {step}");
                    let (idle, in_use, _, made) = p.counts();
                    assert!(made <= size && idle + in_use == made && in_use == held.len());
                }
            }
        }
    }
}
