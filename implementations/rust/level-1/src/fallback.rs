//! fallback: try the first function; if it fails, try the next, with the same input
//! (specs/level-1/fallback/SPEC.md). Proofs: the `fallback` section of `proofs/lean/Uncode/Level1.lean`.
//!
//! The first success wins and nothing after it is run. When all fail, the last error comes out.

/// One function of a fallback.
pub type Step<'a, A, B, E> = Box<dyn Fn(&A) -> Result<B, E> + 'a>;

/// A fallback needs at least one function.
#[derive(Debug, PartialEq)]
pub struct EmptyFallback;

/// Build the fallback. Each function gets a shared reference to the input, so none can change
/// what the next one sees.
pub fn fallback<'a, A: 'a, B: 'a, E: 'a>(fns: Vec<Step<'a, A, B, E>>) -> Result<impl Fn(&A) -> Result<B, E> + 'a, EmptyFallback> {
    if fns.is_empty() {
        return Err(EmptyFallback);
    }
    Ok(move |input: &A| {
        let mut last = None;
        for f in &fns {
            match f(input) {
                Ok(value) => return Ok(value),
                Err(error) => last = Some(error),
            }
        }
        Err(last.expect("a fallback holds at least one function"))
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    fn step<'a>(i: usize, ok: bool, calls: &'a RefCell<Vec<usize>>) -> Step<'a, String, String, String> {
        Box::new(move |x: &String| {
            calls.borrow_mut()[i] += 1;
            if ok { Ok(format!("{x}{i}")) } else { Err(format!("e{i}")) }
        })
    }

    #[test]
    fn s1_s6_s13_the_first_success_wins_and_nothing_after_it_runs() {
        let calls = RefCell::new(vec![0; 4]);
        let f = fallback(vec![step(0, false, &calls), step(1, false, &calls), step(2, true, &calls), step(3, true, &calls)]).unwrap();
        assert_eq!(f(&"v".to_string()), Ok("v2".to_string()));
        assert_eq!(*calls.borrow(), vec![1, 1, 1, 0]);
    }

    #[test]
    fn s4_when_all_fail_the_last_error_comes_out_and_each_ran_once() {
        let calls = RefCell::new(vec![0; 3]);
        let f = fallback(vec![step(0, false, &calls), step(1, false, &calls), step(2, false, &calls)]).unwrap();
        assert_eq!(f(&"v".to_string()), Err("e2".to_string()));
        assert_eq!(*calls.borrow(), vec![1, 1, 1]);
    }

    #[test]
    fn s5_every_function_gets_the_same_input() {
        let seen = RefCell::new(Vec::new());
        let note = |fail: bool| -> Step<i32, i32, &str> {
            let seen = &seen;
            Box::new(move |x: &i32| { seen.borrow_mut().push(*x); if fail { Err("no") } else { Ok(*x) } })
        };
        let f = fallback(vec![note(true), note(true), note(false)]).unwrap();
        assert_eq!(f(&7), Ok(7));
        assert_eq!(*seen.borrow(), vec![7, 7, 7]);
    }

    #[test]
    fn s7_s8_one_function_is_that_function() {
        let double: Step<i32, i32, String> = Box::new(|x| if *x >= 0 { Ok(x * 2) } else { Err("negative".into()) });
        let f = fallback(vec![double]).unwrap();
        assert_eq!((f(&4), f(&-1)), (Ok(8), Err("negative".to_string())));
    }

    #[test]
    fn s9_an_empty_fallback_is_refused() {
        assert!(matches!(fallback::<i32, i32, String>(vec![]), Err(EmptyFallback)));
    }

    #[test]
    fn s14_a_zero_or_empty_result_is_a_success() {
        let ran = RefCell::new(false);
        let zero: Step<i32, i32, String> = Box::new(|_| Ok(0));
        let backup: Step<i32, i32, String> = Box::new(|_| { *ran.borrow_mut() = true; Ok(7) });
        assert_eq!(fallback(vec![zero, backup]).unwrap()(&1), Ok(0));
        assert!(!*ran.borrow());
    }
}
