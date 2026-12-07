//! The Rust bricks of level 1 on the cases of scripts/pure_diff.py: one case per line in, one
//! answer per line out. The forms are described in proofs/lean/diff/PureDiff.lean.
#[path = "../../level-0/examples/pure_diff_common/mod.rs"]
mod pure_diff_common;
use pure_diff_common::{binary, failing, list, num, nums, opt, outcome, read_value, run, show_data, take_list, take_pairs, test, unary};
use std::cell::{Cell, RefCell};
use uncode_level1::*;

/// What a try-catch handler does with the text of an error.
type Handler = Box<dyn Fn(String, &i64) -> Result<i64, String>>;

fn handler(s: &str) -> Handler {
    match s.split_once(':') {
        Some(("recover", k)) => {
            let k = num(k);
            Box::new(move |_, _| Ok(k))
        }
        None if s == "len" => Box::new(|e, _| Ok(e.len() as i64)),
        _ => Box::new(|e, _| Err(format!("w{e}"))),
    }
}

fn joiner(s: &str) -> fn(&[i64]) -> i64 {
    match s {
        "sum" => |xs| xs.iter().sum(),
        "count" => |xs| xs.len() as i64,
        _ => |xs| xs.last().copied().unwrap_or(0),
    }
}

fn answer(key: &str, w: &[&str]) -> Option<String> {
    Some(match key {
        "map map" => {
            let f = unary(w[0]);
            list(&map::map(move |x: &i64| f(*x))(&nums(take_list(&w[1..]).0)))
        }
        "filter filter" => {
            let p = test(w[0]);
            list(&filter::filter(move |x: &i64| p(*x))(&nums(take_list(&w[1..]).0)))
        }
        "filter noting" => {
            let first_time = |mut seen: Vec<i64>, x: &i64| {
                let fresh = !seen.contains(x);
                seen.push(*x);
                (fresh, seen)
            };
            list(&filter::filter_noting(first_time, Vec::new(), &nums(take_list(w).0)).0)
        }
        "reduce reduce" => {
            let f = binary(w[0]);
            reduce::reduce(move |acc: i64, x: &i64| f(acc, *x), num(w[1]))(&nums(take_list(&w[2..]).0)).to_string()
        }
        "reduce nostart" => {
            let f = binary(w[0]);
            opt(&reduce::reduce_no_start(move |acc: i64, x: &i64| f(acc, *x))(&nums(take_list(&w[1..]).0)))
        }
        "pipe pipe" => {
            let (fs, r) = take_list(w);
            pipe::pipe(fs.iter().map(|f| unary(f) as pipe::Step<i64>).collect())(num(r[0])).to_string()
        }
        "pipe failing" => {
            let (fs, r) = take_list(w);
            outcome(pipe::try_pipe(fs.iter().map(|f| failing(f) as pipe::TryStep<i64, String>).collect())(num(r[0])))
        }
        "if-then ifThen" => {
            let (p, f, g) = (test(w[0]), unary(w[1]), unary(w[2]));
            if_then::if_then(move |x: &i64| p(*x), move |x: &i64| f(*x), move |x: &i64| g(*x))(&num(w[3])).to_string()
        }
        "if-then only" => {
            let (p, f) = (test(w[0]), unary(w[1]));
            opt(&if_then::if_then_only(move |x: &i64| p(*x), move |x: &i64| f(*x))(&num(w[2])))
        }
        "guard guard" => {
            let (conds, r) = take_pairs(w);
            let conditions: Vec<guard::Condition<i64>> = conds
                .iter()
                .map(|(p, m)| {
                    let p = test(p);
                    guard::condition(move |x: &i64| p(*x), m)
                })
                .collect();
            match guard::guard(&conditions, &num(r[0])) {
                Ok(v) => format!("ok:{v}"),
                Err(errors) => format!("err:{}", list(&errors)),
            }
        }
        "select select" => {
            let (cs, r) = take_pairs(w);
            let cases: Vec<select::Case<i64, i64>> = cs
                .iter()
                .map(|(p, f)| {
                    let (p, f) = (test(p), unary(f));
                    select::case(move |x: &i64| p(*x), move |x: &i64| f(*x))
                })
                .collect();
            if r[0] == "none" {
                opt(&select::select(cases)(&num(r[1])))
            } else {
                let d = unary(r[0]);
                select::select_or(cases, move |x: &i64| d(*x))(&num(r[1])).to_string()
            }
        }
        "split split" => {
            let (fs, r) = take_list(w);
            let branches = fs
                .iter()
                .map(|f| {
                    let f = unary(f);
                    Box::new(move |x: &i64| f(*x)) as split::Branch<i64, i64>
                })
                .collect();
            list(&split::split(branches)(&num(r[0])))
        }
        "split failing" => {
            let (fs, r) = take_list(w);
            let branches = fs
                .iter()
                .map(|f| {
                    let f = failing(f);
                    Box::new(move |x: &i64| f(*x)) as split::TryBranch<i64, i64, String>
                })
                .collect();
            outcome(split::try_split(branches)(&num(r[0])).map(|v| list(&v)))
        }
        "merge flat" | "merge deep" | "merge lists" => {
            let (a, r) = read_value(w);
            match merge::merge(&a, &read_value(r).0) {
                Ok(v) => show_data(&v),
                Err(e) => format!("refused: {e}"),
            }
        }
        "join join" => join::join(joiner(w[0]))(&nums(take_list(&w[1..]).0)).to_string(),
        "loop iterate" => {
            let (step, done) = (unary(w[0]), test(w[1]));
            let r = r#loop::iterate_until_report(step, move |x: &i64| done(*x), num(w[2]) as usize)(num(w[3]));
            format!("{} {} {}", r.state, r.done, r.steps)
        }
        "fallback fallback" => {
            let (fs, r) = take_list(w);
            let steps = fs
                .iter()
                .map(|f| {
                    let f = failing(f);
                    Box::new(move |x: &i64| f(*x)) as fallback::Step<i64, i64, String>
                })
                .collect();
            match fallback::fallback(steps) {
                Ok(run) => outcome(run(&num(r[0]))),
                Err(_) => "refused".to_string(),
            }
        }
        "try-catch tryCatch" => {
            let (f, h) = (failing(w[0]), handler(w[1]));
            outcome(try_catch::try_catch_err(move |x: &i64| f(*x), h)(&num(w[2])))
        }
        "tap tap" => {
            let log = RefCell::new(Vec::new());
            let r = tap::tap(|v: &i64| log.borrow_mut().push(format!("s{v}")))(num(w[0]));
            format!("{r} {}", list(&log.borrow()))
        }
        "memo memo" => {
            let calls = Cell::new(0);
            let f = unary(w[0]);
            let mut m = memo::Memo::new(|x: &i64| {
                calls.set(calls.get() + 1);
                f(*x)
            });
            let answers: Vec<i64> = nums(take_list(&w[1..]).0).iter().map(|x| m.call(x)).collect();
            format!("{} {}", list(&answers), calls.get())
        }
        _ => return None,
    })
}

fn main() {
    run(answer);
}
