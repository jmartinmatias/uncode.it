//! state-machine: only the allowed moves happen (specs/level-3/state-machine/SPEC.md).
//! Proofs: the `state-machine` section of `proofs/lean/Uncode/Level3.lean`. They are about a
//! model, a table of arrows; this code is that model and is tested against the rules.
//!
//! `send` takes the machine by value and gives back the next one, or the same one with a reason
//! when the event is refused. So a refused event cannot change anything, and a machine is a plain
//! value that can be kept, copied and resumed.

use std::collections::HashMap;
use std::hash::Hash;
use std::rc::Rc;

/// A condition on the context.
pub type Guard<C> = Rc<dyn Fn(&C) -> bool>;
/// What a move does to the context.
pub type Action<C> = Rc<dyn Fn(C) -> C>;

/// One arrow: where to, under which condition, and what it does to the context on the way.
pub struct Move<S, C> {
    pub target: S,
    pub guard: Option<Guard<C>>,
    pub action: Option<Action<C>>,
}

/// A machine's description.
pub struct Table<S, E, C> {
    arrows: HashMap<(S, E), Move<S, C>>,
    entry: HashMap<S, Rc<dyn Fn(C) -> C>>,
    exit: HashMap<S, Rc<dyn Fn(C) -> C>>,
    states: Vec<S>,
}

/// A machine: the state it is in and the data it carries.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Machine<S, C> {
    pub state: S,
    pub context: C,
}

/// Why an event was refused.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Refused {
    NoArrow,
    GuardSaidNo,
    UnknownTarget,
}

/// One accepted move, as told to listeners.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Notice<S, E> {
    pub from: S,
    pub to: S,
    pub event: E,
}

impl<S: Clone + Eq + Hash, E: Clone + Eq + Hash, C: Clone> Table<S, E, C> {
    /// A table over the given states, with no arrows yet.
    pub fn new(states: Vec<S>) -> Self {
        Table { arrows: HashMap::new(), entry: HashMap::new(), exit: HashMap::new(), states }
    }

    pub fn arrow(mut self, from: S, on: E, target: S) -> Self {
        self.arrows.insert((from, on), Move { target, guard: None, action: None });
        self
    }

    pub fn arrow_with(mut self, from: S, on: E, target: S, guard: impl Fn(&C) -> bool + 'static, action: impl Fn(C) -> C + 'static) -> Self {
        self.arrows.insert((from, on), Move { target, guard: Some(Rc::new(guard)), action: Some(Rc::new(action)) });
        self
    }

    pub fn on_entry(mut self, state: S, effect: impl Fn(C) -> C + 'static) -> Self {
        self.entry.insert(state, Rc::new(effect));
        self
    }

    pub fn on_exit(mut self, state: S, effect: impl Fn(C) -> C + 'static) -> Self {
        self.exit.insert(state, Rc::new(effect));
        self
    }

    fn find(&self, m: &Machine<S, C>, event: &E) -> Result<&Move<S, C>, Refused> {
        let mv = self.arrows.get(&(m.state.clone(), event.clone())).ok_or(Refused::NoArrow)?;
        if !self.states.contains(&mv.target) {
            return Err(Refused::UnknownTarget);
        }
        match &mv.guard {
            Some(guard) if !guard(&m.context) => Err(Refused::GuardSaidNo),
            _ => Ok(mv),
        }
    }

    /// Whether the event would be accepted now. Asks exactly what `send` asks.
    pub fn can(&self, m: &Machine<S, C>, event: &E) -> bool {
        self.find(m, event).is_ok()
    }

    /// Send an event: the machine after it. Leave the old state, do the arrow's action, enter
    /// the new state. A refused event gives the reason and leaves `m` as it was.
    pub fn send(&self, m: &Machine<S, C>, event: &E) -> Result<Machine<S, C>, Refused> {
        let mv = self.find(m, event)?;
        let mut context = m.context.clone();
        if let Some(exit) = self.exit.get(&m.state) {
            context = exit(context);
        }
        if let Some(action) = &mv.action {
            context = action(context);
        }
        if let Some(entry) = self.entry.get(&mv.target) {
            context = entry(context);
        }
        Ok(Machine { state: mv.target.clone(), context })
    }

    /// The machine after a list of events, refused ones changing nothing, and the notices given out.
    pub fn run(&self, start: Machine<S, C>, events: &[E]) -> (Machine<S, C>, Vec<Notice<S, E>>) {
        let mut m = start;
        let mut notices = Vec::new();
        for event in events {
            if let Ok(next) = self.send(&m, event) {
                notices.push(Notice { from: m.state.clone(), to: next.state.clone(), event: event.clone() });
                m = next;
            }
        }
        (m, notices)
    }
}

/// A move whose effects can fail: leave, act, enter, each giving a new context or nothing. The
/// move happens whole, or the context is given back exactly as it was. What an effect did to
/// the outside world before failing is not undone.
pub fn whole_move<C: Clone>(
    context: &C,
    exit: impl Fn(C) -> Option<C>,
    action: impl Fn(C) -> Option<C>,
    entry: impl Fn(C) -> Option<C>,
) -> Result<C, C> {
    exit(context.clone()).and_then(action).and_then(entry).ok_or_else(|| context.clone())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Debug, Clone, PartialEq, Eq)]
    struct Ctx {
        n: u32,
        ready: bool,
        log: Vec<&'static str>,
    }

    fn door() -> Table<&'static str, &'static str, Ctx> {
        Table::new(vec!["closed", "open", "sealed"])
            .arrow_with("closed", "OPEN", "open", |c: &Ctx| c.ready, |mut c: Ctx| { c.n += 1; c.log.push("action"); c })
            .arrow_with("closed", "ARM", "closed", |_| true, |mut c: Ctx| { c.ready = true; c })
            .arrow("open", "CLOSE", "closed")
            .arrow("closed", "LOST", "nowhere")
            .on_exit("closed", |mut c: Ctx| { c.log.push("exit closed"); c })
            .on_entry("open", |mut c: Ctx| { c.log.push("enter open"); c })
    }

    fn start() -> Machine<&'static str, Ctx> {
        Machine { state: "closed", context: Ctx { n: 0, ready: false, log: vec![] } }
    }

    const EVENTS: [&str; 6] = ["OPEN", "ARM", "CLOSE", "LOST", "nope", "ARM"];

    // Rules proved in Lean, about a model. These tests hold this code to them, over every list
    // of up to five events drawn from EVENTS.
    #[test]
    fn rules_over_every_short_run() {
        let t = door();
        for len in 0..=5u32 {
            for code in 0..6u32.pow(len) {
                let events: Vec<&str> = (0..len).map(|i| EVENTS[(code / 6u32.pow(i) % 6) as usize]).collect();
                let (m, notices) = t.run(start(), &events);
                assert!(["closed", "open", "sealed"].contains(&m.state)); // stays in known states
                assert!(notices.len() <= events.len()); // at most one notice per event
                for split in 0..=events.len() {
                    let (half, _) = t.run(start(), &events[..split]);
                    assert_eq!(t.run(half, &events[split..]).0, m); // a run can be resumed
                }
                for e in EVENTS {
                    let sent = t.send(&m, &e);
                    assert_eq!(t.can(&m, &e), sent.is_ok()); // can agrees with send
                    if sent.is_err() {
                        assert_eq!(t.run(m.clone(), &[e]).0, m); // a refused event changes nothing
                    }
                }
            }
        }
    }

    #[test]
    fn a_move_happens_whole_or_not_at_all() {
        // machine_whole_move_or_none, machine_a_failed_effect_changes_nothing,
        // machine_effects_that_never_fail_are_send
        let step = |bad: i64, add: i64| move |c: i64| if c == bad { None } else { Some(c + add) };
        for c in -3..=3i64 {
            assert_eq!(whole_move(&c, step(99, 1000), step(99, 10), step(99, 1)), Ok(c + 1011));
            assert_eq!(whole_move(&c, step(c, 1000), step(99, 10), step(99, 1)), Err(c));
            assert_eq!(whole_move(&c, step(99, 1000), step(c + 1000, 10), step(99, 1)), Err(c));
            assert_eq!(whole_move(&c, step(99, 1000), step(99, 10), step(c + 1010, 1)), Err(c));
        }
    }

    #[test]
    fn scenarios() {
        let t = door();
        assert_eq!(t.send(&start(), &"OPEN"), Err(Refused::GuardSaidNo));
        assert_eq!(t.send(&start(), &"nope"), Err(Refused::NoArrow));
        assert_eq!(t.send(&start(), &"LOST"), Err(Refused::UnknownTarget));
        let (m, notices) = t.run(start(), &["OPEN", "ARM", "LOST", "OPEN", "OPEN", "CLOSE"]);
        assert_eq!(m.state, "closed");
        assert_eq!(m.context.log, vec!["exit closed", "exit closed", "action", "enter open"]); // leave, action, enter
        let moves: Vec<_> = notices.iter().map(|n| (n.from, n.to, n.event)).collect();
        assert_eq!(moves, vec![("closed", "closed", "ARM"), ("closed", "open", "OPEN"), ("open", "closed", "CLOSE")]);
        let sealed = Machine { state: "sealed", context: start().context };
        assert_eq!(t.run(sealed.clone(), &EVENTS).0, sealed); // no way out is final
    }
}
