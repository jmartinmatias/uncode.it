//! split: one input to several functions, the results in the order of the functions
//! (specs/level-1/split/SPEC.md; proofs: `split_*` in `proofs/lean/Uncode/Level1.lean`).
//! Every function gets a shared reference to the same input, so none can change what the
//! others see.

use std::thread;

/// One function of a split.
pub type Branch<'a, A, B> = Box<dyn Fn(&A) -> B + 'a>;
/// One function that can fail.
pub type TryBranch<'a, A, B, E> = Box<dyn Fn(&A) -> Result<B, E> + 'a>;
/// One function for the at-once form: it runs on its own thread.
pub type Runner<A, B, E> = Box<dyn FnOnce(&A) -> Result<B, E> + Send>;

/// One result per function, in order. No functions give no results.
pub fn split<'a, A: 'a, B: 'a>(fns: Vec<Branch<'a, A, B>>) -> impl Fn(&A) -> Vec<B> + 'a {
    move |input| fns.iter().map(|f| f(input)).collect()
}

/// One after the other: the first failure by position comes out and the functions after it
/// are not run.
pub fn try_split<'a, A: 'a, B: 'a, E: 'a>(fns: Vec<TryBranch<'a, A, B, E>>) -> impl Fn(&A) -> Result<Vec<B>, E> + 'a {
    move |input| fns.iter().map(|f| f(input)).collect()
}

/// All at once, each on its own thread, and wait for all. The results are in the order of the
/// functions, not the order they finished in. If any fails, the failure of the first by
/// position comes out.
pub fn split_at_once<A, B, E>(fns: Vec<Runner<A, B, E>>, input: &A) -> Result<Vec<B>, E>
where
    A: Sync,
    B: Send,
    E: Send,
{
    thread::scope(|scope| {
        let handles: Vec<_> = fns.into_iter().map(|f| scope.spawn(move || f(input))).collect();
        handles.into_iter().map(|h| h.join().expect("a function of the split panicked")).collect()
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;
    use std::time::{Duration, Instant};

    #[test]
    fn s1_s3_s4_s5_one_result_per_function_in_order() {
        let fns: Vec<Branch<i32, i32>> = vec![Box::new(|x| x * 2), Box::new(|x| x + 1)];
        assert_eq!(split(fns)(&5), vec![10, 6]);
        assert_eq!(split(vec![Box::new(|x: &i32| x * 2) as Branch<i32, i32>])(&5), vec![10]);
        assert_eq!(split(Vec::<Branch<i32, i32>>::new())(&42), Vec::<i32>::new());
    }

    #[test]
    fn s6_every_function_gets_the_same_input() {
        let seen = RefCell::new(Vec::new());
        let note = || -> Branch<String, usize> { let seen = &seen; Box::new(move |x: &String| { seen.borrow_mut().push(x.clone()); x.len() }) };
        split(vec![note(), note()])(&"original".to_string());
        assert_eq!(*seen.borrow(), vec!["original", "original"]);
    }

    #[test]
    fn s12_when_a_function_fails_the_ones_after_it_are_not_run() {
        let calls = RefCell::new(vec![0, 0, 0]);
        let f = |i: usize, fail: bool| -> TryBranch<i32, usize, String> {
            let calls = &calls;
            Box::new(move |_| { calls.borrow_mut()[i] += 1; if fail { Err(format!("f{i}")) } else { Ok(i) } })
        };
        assert_eq!(try_split(vec![f(0, false), f(1, true), f(2, false)])(&1), Err("f1".to_string()));
        assert_eq!(*calls.borrow(), vec![1, 1, 0]);
        assert_eq!(try_split(vec![f(0, false), f(2, false)])(&1), Ok(vec![0, 2]));
    }

    #[test]
    fn s15_two_lists_of_functions_one_after_the_other() {
        let f = || -> Branch<i32, i32> { Box::new(|x| x + 1) };
        let g = || -> Branch<i32, i32> { Box::new(|x| x * 3) };
        let h = || -> Branch<i32, i32> { Box::new(|x| x - 2) };
        let mut joined = split(vec![f(), g()])(&5);
        joined.extend(split(vec![h()])(&5));
        assert_eq!(split(vec![f(), g(), h()])(&5), joined);
    }

    fn after(ms: u64, outcome: Result<&'static str, &'static str>) -> Runner<i32, &'static str, &'static str> {
        Box::new(move |_| { thread::sleep(Duration::from_millis(ms)); outcome })
    }

    #[test]
    fn s8_s9_at_once_and_in_function_order_not_finishing_order() {
        let start = Instant::now();
        let got = split_at_once(vec![after(500, Ok("slow")), after(10, Ok("fast")), after(500, Ok("also slow"))], &1);
        assert_eq!(got, Ok(vec!["slow", "fast", "also slow"]));
        assert!(start.elapsed() < Duration::from_millis(800)); // one after the other: 1010 ms (changed 29 Nov 2026: was 100 ms steps and 180)
    }

    #[test]
    fn at_once_the_failure_of_the_first_by_position_comes_out() {
        assert_eq!(split_at_once(vec![after(30, Err("first")), after(1, Err("second"))], &1), Err("first"));
        assert_eq!(split_at_once(Vec::<Runner<i32, i32, &str>>::new(), &1), Ok(vec![]));
    }
}
