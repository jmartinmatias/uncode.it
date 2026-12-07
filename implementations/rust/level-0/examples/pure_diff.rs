//! The Rust bricks of level 0 on the cases of scripts/pure_diff.py: one case per line in, one
//! answer per line out. The forms are described in proofs/lean/diff/PureDiff.lean.
mod pure_diff_common;
use pure_diff_common::{binary, list, num, nums, read_value, run, take_list, test, unary};
use std::rc::Rc;
use uncode_level0::and::Pred;
use uncode_level0::*;

fn float(s: &str) -> f64 {
    if s == "nan" {
        f64::NAN
    } else {
        num(s) as f64
    }
}

fn option(s: &str) -> Option<i64> {
    if s == "none" {
        nothing::nothing()
    } else {
        Some(num(s))
    }
}

fn tests(ps: &[&str]) -> Vec<Pred<i64>> {
    ps.iter()
        .map(|p| {
            let t = test(p);
            Box::new(move |x: &i64| t(*x)) as Pred<i64>
        })
        .collect()
}

fn answer(key: &str, w: &[&str]) -> Option<String> {
    let flag = |s: &str| s == "true";
    Some(match key {
        "identity identity" => identity::identity(num(w[0])).to_string(),
        "compose compose" => compose::compose(unary(w[0]), unary(w[1]))(num(w[2])).to_string(),
        "compose right" => compose::compose_right(unary(w[0]), unary(w[1]))(num(w[2])).to_string(),
        "compose all" => {
            let (fs, r) = take_list(w);
            compose::compose_all(fs.iter().map(|f| unary(f)).collect())(num(r[0])).to_string()
        }
        "constant constant" => constant::constant::<i64, i64>(num(w[0]))(num(w[1])).to_string(),
        "converge converge" => {
            let (f, g) = (unary(w[1]), unary(w[2]));
            converge::converge(binary(w[0]), move |x: &i64| f(*x), move |x: &i64| g(*x))(num(w[3])).to_string()
        }
        "apply apply" => apply::apply(unary(w[0]), num(w[1])).to_string(),
        "apply to" => apply::apply_to::<i64, i64, _>(num(w[0]))(unary(w[1])).to_string(),
        "apply later" => apply::apply_later(unary(w[0]), num(w[1]))().to_string(),
        "flip flip" => flip::flip(binary(w[0]))(num(w[1]), num(w[2])).to_string(),
        "curry curry" => {
            let f = Rc::new(binary(w[0]));
            curry::curry(move |a: i64, b: i64| f(a, b))(num(w[1]))(num(w[2])).to_string()
        }
        "partial partial" => partial::partial(binary(w[0]), num(w[1]))(num(w[2])).to_string(),
        "not not" => not::not(flag(w[0])).to_string(),
        "not fn" => {
            let p = test(w[0]);
            not::not_fn(move |x: &i64| p(*x))(&num(w[1])).to_string()
        }
        "and and" => and::and(flag(w[0]), flag(w[1])).to_string(),
        "and fn" => {
            let (p, q) = (test(w[0]), test(w[1]));
            and::and_fn(move |x: &i64| p(*x), move |x: &i64| q(*x))(&num(w[2])).to_string()
        }
        "and all" => {
            let (ps, r) = take_list(w);
            and::and_all(tests(ps))(&num(r[0])).to_string()
        }
        "or or" => or::or(flag(w[0]), flag(w[1])).to_string(),
        "or fn" => {
            let (p, q) = (test(w[0]), test(w[1]));
            or::or_fn(move |x: &i64| p(*x), move |x: &i64| q(*x))(&num(w[2])).to_string()
        }
        "or all" => {
            let (ps, r) = take_list(w);
            or::or_all(tests(ps))(&num(r[0])).to_string()
        }
        "pair pair" => {
            let p = pair::pair(num(w[0]), num(w[1]));
            list(&[pair::first(p), pair::second(p)])
        }
        "pair map" => {
            let p = pair::map_pair(unary(w[0]), unary(w[1]), pair::pair(num(w[2]), num(w[3])));
            list(&[pair::first(p), pair::second(p)])
        }
        "nothing is" => nothing::is_nothing(&option(w[0])).to_string(),
        "nothing default" => nothing::with_default(option(w[0]), num(w[1])).to_string(),
        "noop noop" => {
            let () = noop::noop(num(w[0]));
            "unit".to_string()
        }
        "clone clone" => list(&clone::clone(&nums(take_list(w).0))),
        "is-type type" => is_type::is_type(&read_value(w).0).to_string(),
        "is-type number" => is_type::is_number(&read_value(w).0).to_string(),
        "is-type nothing" => is_type::is_nothing_type(&read_value(w).0).to_string(),
        "equals equals" => equals::equals(&float(w[0]), &float(w[1])).to_string(),
        "equals deep" => {
            let (a, r) = read_value(w);
            equals::deep_equals(&a, &read_value(r).0).to_string()
        }
        "compare compare" => compare::compare(&float(w[0]), &float(w[1])).to_string(),
        "compare by" => {
            let f = unary(w[0]);
            compare::compare_by(move |x: &i64| f(*x))(&num(w[1]), &num(w[2])).to_string()
        }
        "compare reverse" => compare::reverse_compare(|a: &f64, b: &f64| compare::compare(a, b))(&float(w[0]), &float(w[1])).to_string(),
        _ => return None,
    })
}

fn main() {
    run(answer);
}
