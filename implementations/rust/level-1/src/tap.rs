//! tap: run a side effect on a value and pass the value through unchanged
//! (specs/level-1/tap/SPEC.md; proofs: `tap_passes_value_through`, `two_taps`).

/// A function that calls `effect` once with a reference to its value, then returns the value.
/// The effect cannot change what flows on: it only gets a shared reference.
pub fn tap<A, F: FnMut(&A)>(mut effect: F) -> impl FnMut(A) -> A {
    move |value| {
        effect(&value);
        value
    }
}

/// The same for an effect that can fail: its error stops the flow, as the spec asks.
pub fn try_tap<A, E, F: FnMut(&A) -> Result<(), E>>(mut effect: F) -> impl FnMut(A) -> Result<A, E> {
    move |value| {
        effect(&value)?;
        Ok(value)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    #[test]
    fn the_value_passes_through_and_the_effect_runs_once() {
        let seen = RefCell::new(Vec::new());
        let mut t = tap(|x: &i32| seen.borrow_mut().push(*x));
        assert_eq!(t(7), 7);
        assert_eq!(*seen.borrow(), vec![7]);
    }

    #[test]
    fn two_taps_run_in_order_and_leave_the_value_alone() {
        let log = RefCell::new(Vec::new());
        let mut a = tap(|x: &String| log.borrow_mut().push(format!("a:{x}")));
        let mut b = tap(|x: &String| log.borrow_mut().push(format!("b:{x}")));
        assert_eq!(b(a("v".to_string())), "v");
        assert_eq!(*log.borrow(), vec!["a:v", "b:v"]);
    }

    #[test]
    fn a_failing_effect_stops_the_flow() {
        let mut t = try_tap(|x: &i32| if *x < 0 { Err("negative") } else { Ok(()) });
        assert_eq!(t(1), Ok(1));
        assert_eq!(t(-1), Err("negative"));
    }
}
