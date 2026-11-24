//! validator: checks that give the value back, or say what is wrong (specs/level-2/validator/SPEC.md).
//! Proofs: the `validator` section of `proofs/lean/Uncode/Level2.lean`. They are about a model;
//! this code is tested against the same rules, not proved.
//!
//! A validator takes a value and gives `Ok(value)` or `Err(messages)`. There are two ways to
//! run several: `validate` stops at the first that fails; `validate_all` runs every rule and
//! collects every message. The two never disagree on pass or fail.

/// A validator over values of type `T` with messages of type `M`.
pub type Validator<T, M> = Box<dyn Fn(T) -> Result<T, Vec<M>>>;

/// The validator that always passes.
pub fn pass<T: 'static, M: 'static>() -> Validator<T, M> {
    Box::new(Ok)
}

/// The validator that always fails, with nothing to say.
pub fn fail<T: 'static, M: 'static>() -> Validator<T, M> {
    Box::new(|_| Err(Vec::new()))
}

/// Both must pass, the first one first. The second sees what the first gave back.
pub fn and<T: 'static, M: 'static>(v1: Validator<T, M>, v2: Validator<T, M>) -> Validator<T, M> {
    Box::new(move |x| v1(x).and_then(&v2))
}

/// Either may pass, the first one first; the second is tried only if the first fails.
/// If both fail, the messages of both are kept, the first side's first.
pub fn or<T: Clone + 'static, M: 'static>(v1: Validator<T, M>, v2: Validator<T, M>) -> Validator<T, M> {
    Box::new(move |x: T| match v1(x.clone()) {
        Ok(value) => Ok(value),
        Err(mut first) => v2(x).map_err(|second| {
            first.extend(second);
            first
        }),
    })
}

/// Change the value after it has passed. A failure passes through and `f` is not called.
pub fn map<T: 'static, M: 'static>(v: Validator<T, M>, f: impl Fn(T) -> T + 'static) -> Validator<T, M> {
    Box::new(move |x| v(x).map(&f))
}

/// Run them in order and stop at the first that fails.
pub fn validate<T, M>(validators: &[Validator<T, M>], value: T) -> Result<T, Vec<M>> {
    validators.iter().try_fold(value, |current, v| v(current))
}

/// A rule: a check, and the message to give when the check fails.
pub struct Rule<T, M> {
    pub check: Box<dyn Fn(&T) -> bool>,
    pub message: Box<dyn Fn(&T) -> M>,
}

impl<T, M> Rule<T, M> {
    pub fn new(check: impl Fn(&T) -> bool + 'static, message: impl Fn(&T) -> M + 'static) -> Self {
        Rule { check: Box::new(check), message: Box::new(message) }
    }
}

/// The messages of every rule that fails, in the order of the rules. Every rule is looked at once.
pub fn collect<T, M>(rules: &[Rule<T, M>], value: &T) -> Vec<M> {
    rules.iter().filter(|r| !(r.check)(value)).map(|r| (r.message)(value)).collect()
}

/// Run every rule, whatever the others said. The value back, or every message.
pub fn validate_all<T, M>(rules: &[Rule<T, M>], value: T) -> Result<T, Vec<M>> {
    let messages = collect(rules, &value);
    if messages.is_empty() {
        Ok(value)
    } else {
        Err(messages)
    }
}

/// Run the rules in order and stop at the first that fails, with its one message.
pub fn validate_first<T, M>(rules: &[Rule<T, M>], value: T) -> Result<T, Vec<M>> {
    match rules.iter().find(|r| !(r.check)(&value)) {
        Some(r) => Err(vec![(r.message)(&value)]),
        None => Ok(value),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::Cell;
    use std::rc::Rc;

    type V = Validator<i64, String>;
    const INPUTS: [i64; 8] = [-3, -2, 0, 1, 2, 50, 101, 200];

    fn rules() -> Vec<Rule<i64, String>> {
        vec![
            Rule::new(|x| *x > 0, |_| "positive".to_string()),
            Rule::new(|x| *x % 2 == 0, |x| format!("{x} is odd")),
            Rule::new(|x| *x < 100, |_| "under 100".to_string()),
        ]
    }

    fn of(i: usize) -> V {
        Box::new(move |x| validate_first(&rules()[i..=i], x))
    }

    #[test]
    fn s1_s2_s3_collect_all_passes_exactly_when_every_rule_passes_and_gives_every_message() {
        for x in INPUTS {
            let failing: Vec<String> = rules().iter().filter(|r| !(r.check)(&x)).map(|r| (r.message)(&x)).collect();
            let out = validate_all(&rules(), x);
            if failing.is_empty() {
                assert_eq!(out, Ok(x), "S9: the value comes back as it was");
            } else {
                assert_eq!(out, Err(failing));
            }
        }
        assert_eq!(validate_all(&rules()[..2], -3), Err(vec!["positive".to_string(), "-3 is odd".to_string()]));
    }

    #[test]
    fn s4_collect_all_looks_at_every_rule_exactly_once() {
        let calls = Rc::new(Cell::new(0));
        let counted: Vec<Rule<i64, &str>> = (0..3)
            .map(|_| {
                let c = calls.clone();
                Rule::new(move |_| { c.set(c.get() + 1); false }, |_| "m")
            })
            .collect();
        assert_eq!(validate_all(&counted, 1), Err(vec!["m", "m", "m"]));
        assert_eq!(calls.get(), 3);
    }

    #[test]
    fn s6_no_rules_and_no_validators_pass() {
        assert_eq!(validate_all::<i64, String>(&[], 7), Ok(7));
        assert_eq!(validate::<i64, String>(&[], 7), Ok(7));
    }

    #[test]
    fn the_two_modes_agree_and_the_first_error_is_the_first_collected() {
        for x in INPUTS {
            let all = validate_all(&rules(), x);
            let first = validate_first(&rules(), x);
            let chain = validate(&[of(0), of(1), of(2)], x);
            assert_eq!(all.is_ok(), first.is_ok());
            assert_eq!(first, chain);
            if let (Err(every), Err(one)) = (all, first) {
                assert_eq!(one, vec![every[0].clone()]);
            }
        }
    }

    #[test]
    fn stopping_at_the_first_failure_runs_nothing_after_it() {
        let ran = Rc::new(Cell::new(false));
        let r = ran.clone();
        let spy: V = Box::new(move |x| { r.set(true); Ok(x) });
        assert_eq!(validate(&[of(0), spy], -3), Err(vec!["positive".to_string()]));
        assert!(!ran.get());
    }

    #[test]
    fn and_can_be_bracketed_either_way_and_pass_is_its_identity() {
        for x in INPUTS {
            assert_eq!(and(and(of(0), of(1)), of(2))(x), and(of(0), and(of(1), of(2)))(x));
            assert_eq!(and(pass(), of(0))(x), of(0)(x));
            assert_eq!(and(of(0), pass())(x), of(0)(x));
            assert_eq!(and(of(0), of(1))(x).is_ok(), of(0)(x).is_ok() && of(1)(x).is_ok());
        }
    }

    #[test]
    fn or_can_be_bracketed_either_way_fail_is_its_identity_and_no_message_is_lost() {
        for x in INPUTS {
            assert_eq!(or(or(of(0), of(1)), of(2))(x), or(of(0), or(of(1), of(2)))(x));
            assert_eq!(or(fail(), of(0))(x), of(0)(x));
            assert_eq!(or(of(0), fail())(x), of(0)(x));
        }
        assert_eq!(or(of(0), of(1))(-3), Err(vec!["positive".to_string(), "-3 is odd".to_string()]));
        let ran = Rc::new(Cell::new(false));
        let r = ran.clone();
        let spy: V = Box::new(move |x| { r.set(true); Ok(x) });
        assert_eq!(or(of(0), spy)(5), Ok(5));
        assert!(!ran.get(), "the first pass wins and the second is not run");
    }

    #[test]
    fn map_changes_a_passed_value_and_leaves_a_failure_alone() {
        for x in INPUTS {
            assert_eq!(map(of(0), |v| v)(x), of(0)(x));
        }
        assert_eq!(map(of(0), |v| v * 2)(4), Ok(8));
        assert_eq!(map(of(0), |_| panic!("ran"))(-4), Err(vec!["positive".to_string()]));
    }
}
