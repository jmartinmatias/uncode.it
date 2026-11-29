//! notification-system: channel order, urgent at once, never in quiet hours, held messages not lost
//! (specs/level-4/notification-system/SPEC.md). Proofs: the `notification` section of
//! `proofs/lean/Uncode/Level4.lean`. This is the model they are about. Time is in minutes.

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Msg {
    pub id: u32,
    pub user: u32,
    pub urgent: bool,
    pub channel: Option<u32>,
}

pub struct Cfg {
    /// Quiet hours (start hour, end hour) of each user, if any.
    pub quiet: Vec<Option<(u64, u64)>>,
    pub pref: Vec<Option<u32>>,
    pub default: u32,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Wait {
    pub m: Msg,
    pub due: u64,
    pub key: Option<u32>,
}

#[derive(Clone, Debug, Default, PartialEq)]
pub struct State {
    pub waiting: Vec<Wait>,
    /// (message id, channel, time)
    pub sent: Vec<(u32, u32, u64)>,
}

pub fn hour(t: u64) -> u64 {
    t / 60 % 24
}

pub fn quiet(s: u64, e: u64, h: u64) -> bool {
    if s <= e { s <= h && h < e } else { s <= h || h < e }
}

/// The next time, after `t`, at which the hour turns `e`.
pub fn next_end(e: u64, t: u64) -> u64 {
    let d = t / 1440 * 1440 + e * 60;
    if t < d { d } else { d + 1440 }
}

fn quiet_of(c: &Cfg, u: u32) -> Option<(u64, u64)> {
    c.quiet.get(u as usize).copied().flatten()
}

pub fn held(c: &Cfg, m: &Msg, t: u64) -> bool {
    !m.urgent && quiet_of(c, m.user).is_some_and(|(s, e)| quiet(s, e, hour(t)))
}

/// When a message sent at `t` goes.
pub fn due_at(c: &Cfg, m: &Msg, t: u64) -> u64 {
    match quiet_of(c, m.user) {
        Some((_, e)) if held(c, m, t) => next_end(e, t),
        _ => t,
    }
}

pub fn channel(c: &Cfg, m: &Msg) -> u32 {
    m.channel.or(c.pref.get(m.user as usize).copied().flatten()).unwrap_or(c.default)
}

pub fn send(c: &Cfg, st: &mut State, m: Msg, t: u64) {
    if held(c, &m, t) {
        st.waiting.push(Wait { m, due: due_at(c, &m, t), key: None });
    } else {
        st.sent.push((m.id, channel(c, &m), t));
    }
}

/// A tick at `t`: every waiting message that is due is sent by the same rule, the rest wait.
pub fn tick(c: &Cfg, st: &mut State, t: u64) {
    let (due, rest): (Vec<Wait>, Vec<Wait>) = st.waiting.drain(..).partition(|w| w.due <= t);
    st.waiting = rest;
    for w in due {
        send(c, st, w.m, t);
    }
}

pub fn cancel(st: &mut State, k: u32) {
    st.waiting.retain(|w| w.key != Some(k));
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cfg(seed: u64) -> Cfg {
        Cfg {
            quiet: vec![Some((22, 7)), if seed.is_multiple_of(2) { None } else { Some(((seed * 5) % 24, seed % 24)) }, Some((9, 17))],
            pref: vec![if seed.is_multiple_of(3) { None } else { Some((seed % 4) as u32) }, None, Some(2)],
            default: 0,
        }
    }

    fn msg(seed: u64, i: u64) -> Msg {
        let x = seed * 7 + i * 13;
        Msg { id: i as u32, user: (x % 3) as u32, urgent: x.is_multiple_of(5), channel: if x.is_multiple_of(4) { Some((x % 3) as u32) } else { None } }
    }

    #[test]
    fn a_message_sent_at_23_goes_at_7_the_next_day() {
        let c = cfg(1);
        let mut st = State::default();
        send(&c, &mut st, Msg { id: 1, user: 0, urgent: false, channel: None }, 1380);
        tick(&c, &mut st, 1859);
        assert!(st.sent.is_empty());
        tick(&c, &mut st, 1860);
        assert_eq!(st.sent, vec![(1, 1, 1860)]);
    }

    #[test]
    fn the_rules_hold_on_many_runs() {
        for seed in 0..2000u64 {
            let c = cfg(seed);
            for i in 0..12u64 {
                let m = msg(seed, i);
                let t = (seed * 37 + i * 211) % 4320;
                // notify_channel_order
                let want = m.channel.or(c.pref[m.user as usize]).unwrap_or(0);
                assert_eq!(channel(&c, &m), want);
                // notify_urgent_goes_now
                if m.urgent {
                    assert_eq!(due_at(&c, &m, t), t);
                }
                // notify_never_in_quiet_hours
                if let (false, Some((s, e))) = (m.urgent, quiet_of(&c, m.user)) {
                    let at = due_at(&c, &m, t);
                    assert!(!quiet(s, e, hour(at)) && t <= at && at <= t + 1440);
                }
                // notify_due_is_sent
                let mut st = State { waiting: vec![Wait { m, due: t, key: None }], sent: vec![] };
                tick(&c, &mut st, t);
                if !held(&c, &m, t) {
                    assert!(st.sent.contains(&(m.id, channel(&c, &m), t)));
                }
            }
            // notify_cancelled_never_goes
            let mut st = State {
                waiting: (0..seed % 6).map(|j| Wait { m: msg(seed, j), due: j, key: Some((j % 3) as u32) }).collect(),
                sent: vec![],
            };
            let k = (seed % 3) as u32;
            cancel(&mut st, k);
            assert!(st.waiting.iter().all(|w| w.key != Some(k)));
        }
    }
}
