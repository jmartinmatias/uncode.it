//! pipe: hand a value through the steps, left to right
//! (specs/level-1/pipe/SPEC.md; proofs: `pipe_*` in `proofs/lean/Uncode/Level1.lean`).

/// One step of a pipe of same-typed steps.
pub type Step<'a, A> = Box<dyn Fn(A) -> A + 'a>;
/// One step that can fail.
pub type TryStep<'a, A, E> = Box<dyn Fn(A) -> Result<A, E> + 'a>;

/// An empty pipe changes nothing; a pipe of one step is that step.
pub fn pipe<'a, A: 'a>(steps: Vec<Step<'a, A>>) -> impl Fn(A) -> A + 'a {
    move |input| steps.iter().fold(input, |acc, step| step(acc))
}

/// Steps that can fail: the first failure comes out and no later step runs.
pub fn try_pipe<'a, A: 'a, E: 'a>(steps: Vec<TryStep<'a, A, E>>) -> impl Fn(A) -> Result<A, E> + 'a {
    move |input| {
        let mut value = input;
        for step in &steps {
            value = step(value)?;
        }
        Ok(value)
    }
}

/// Two steps of different types, checked by the compiler.
pub fn pipe2<A, B, C>(f: impl Fn(A) -> B, g: impl Fn(B) -> C) -> impl Fn(A) -> C {
    move |x| g(f(x))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;

    fn inc<'a>() -> Step<'a, i32> { Box::new(|x| x + 1) }
    fn triple<'a>() -> Step<'a, i32> { Box::new(|x| x * 3) }
    fn minus2<'a>() -> Step<'a, i32> { Box::new(|x| x - 2) }

    #[test]
    fn empty_single_and_left_to_right() {
        assert_eq!(pipe::<i32>(vec![])(5), 5);
        assert_eq!(pipe(vec![triple()])(5), 15);
        assert_eq!(pipe(vec![inc(), triple()])(5), 18);
        assert_eq!(pipe(vec![triple(), inc()])(5), 16);
    }

    #[test]
    fn s13_pipes_join_end_to_end() {
        let joined: Vec<Step<i32>> = vec![Box::new(pipe(vec![inc(), triple()])), Box::new(pipe(vec![minus2()]))];
        assert_eq!(pipe(joined)(5), pipe(vec![inc(), triple(), minus2()])(5));
    }

    #[test]
    fn a_failing_step_stops_the_pipe() {
        let ran = RefCell::new(Vec::new());
        let note = |name: &'static str, fail: bool| -> TryStep<i32, String> {
            let ran = &ran;
            Box::new(move |x| { ran.borrow_mut().push(name); if fail { Err(format!("{name} failed")) } else { Ok(x + 1) } })
        };
        assert_eq!(try_pipe(vec![note("a", false), note("b", true), note("c", false)])(0), Err("b failed".to_string()));
        assert_eq!(*ran.borrow(), vec!["a", "b"]);
        ran.borrow_mut().clear();
        assert_eq!(try_pipe(vec![note("a", false), note("c", false)])(0), Ok(2));
    }

    #[test]
    fn two_steps_of_different_types() {
        assert_eq!(pipe2(|x: &str| x.len(), |n: usize| n * 2)("abc"), 6);
    }
}
