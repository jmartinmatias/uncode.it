//! emitter: tell everyone who asked to be told (specs/level-2/emitter/SPEC.md).
//! Proofs: the `emitter` section of `proofs/lean/Uncode/Level2.lean`. They are about a model;
//! this code is that model and is tested against the rules.
//!
//! The emitter keeps who listens to what, in the order they subscribed. `emit` does not call
//! anything itself: it gives back the numbers of the listeners to call, in order, and the caller
//! runs them. That keeps "who is told, and when" apart from "what they do", which is the part
//! the rules are about.

/// One subscription.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Listener<E> {
    pub id: usize,
    pub event: E,
    pub once: bool,
}

/// Who listens to what, in the order they subscribed.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Emitter<E> {
    listeners: Vec<Listener<E>>,
    next_id: usize,
}

impl<E: PartialEq> Default for Emitter<E> {
    fn default() -> Self {
        Self::new()
    }
}

impl<E: PartialEq> Emitter<E> {
    pub fn new() -> Self {
        Emitter { listeners: Vec::new(), next_id: 0 }
    }

    fn add(&mut self, event: E, once: bool) -> usize {
        let id = self.next_id;
        self.next_id += 1;
        self.listeners.push(Listener { id, event, once });
        id
    }

    /// Listen to `event` until unsubscribed. Gives the listener's number.
    pub fn on(&mut self, event: E) -> usize {
        self.add(event, false)
    }

    /// Listen to `event` once only.
    pub fn once(&mut self, event: E) -> usize {
        self.add(event, true)
    }

    /// Unsubscribe by number. Doing it twice, or with an unknown number, changes nothing.
    pub fn off(&mut self, id: usize) {
        self.listeners.retain(|l| l.id != id);
    }

    /// Emit `event`: the numbers of its listeners, in the order they subscribed. Its once-only
    /// listeners are unsubscribed.
    pub fn emit(&mut self, event: &E) -> Vec<usize> {
        let called = self.listeners.iter().filter(|l| &l.event == event).map(|l| l.id).collect();
        self.listeners.retain(|l| !(&l.event == event && l.once));
        called
    }

    /// Unsubscribe everyone.
    pub fn clear(&mut self) {
        self.listeners.clear();
    }

    /// How many listen to `event`.
    pub fn listener_count(&self, event: &E) -> usize {
        self.listeners.iter().filter(|l| &l.event == event).count()
    }

    /// Everyone subscribed, in order.
    pub fn listeners(&self) -> &[Listener<E>] {
        &self.listeners
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn holdouts() {
        let mut e = Emitter::new();
        let a = e.on("x");
        let _other = e.on("y");
        let b = e.on("x");
        let c = e.once("x");
        assert_eq!(e.emit(&"x"), vec![a, b, c]); // in the order they subscribed, and no others
        assert_eq!(e.emit(&"x"), vec![a, b]); // once is gone
        assert_eq!(e.emit(&"nobody"), Vec::<usize>::new());
        e.off(a);
        e.off(a);
        assert_eq!(e.emit(&"x"), vec![b]);
        assert_eq!(e.listener_count(&"y"), 1);
        e.clear();
        assert_eq!(e.emit(&"x"), Vec::<usize>::new());
    }

    // Rules proved in Lean, about a model. These tests hold this code to them, over every mix of
    // three events and once or lasting, for up to six listeners.
    #[test]
    fn rules_over_small_emitters() {
        for size in 0..=6u32 {
            for mix in 0..6u32.pow(size) {
                let mut e = Emitter::new();
                let mut m = mix;
                for _ in 0..size {
                    if (m % 6) / 3 == 0 { e.on(m % 3) } else { e.once(m % 3) };
                    m /= 6;
                }
                for event in 0..3u32 {
                    let before = e.clone();
                    let mut now = e.clone();
                    let called = now.emit(&event);
                    let want: Vec<usize> = before.listeners().iter().filter(|l| l.event == event).map(|l| l.id).collect();
                    assert_eq!(called, want); // emitter_calls_listeners_in_order, only subscribers
                    assert!(now.listeners().iter().all(|l| !(l.event == event && l.once))); // once gone
                    let kept: Vec<_> = before.listeners().iter().filter(|l| !(l.event == event && l.once)).cloned().collect();
                    assert_eq!(now.listeners(), &kept[..]); // keeps the rest, only removes, same order
                    let again = now.emit(&event);
                    assert!(again.iter().all(|id| !before.listeners()[*id].once)); // once not called twice
                    for id in 0..size as usize {
                        let mut off = before.clone();
                        off.off(id);
                        let mut all = Vec::new();
                        for ev in [event, (event + 1) % 3, event] {
                            all.extend(off.emit(&ev));
                        }
                        assert!(!all.contains(&id)); // emitter_unsubscribed_is_never_called
                    }
                }
            }
        }
    }
}
