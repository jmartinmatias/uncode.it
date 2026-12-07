//! The Rust bricks of level 2 on the cases of scripts/pure_diff.py: one case per line in, one
//! answer per line out. The forms are described in proofs/lean/diff/PureDiff.lean.
#[path = "../../level-0/examples/pure_diff_common/mod.rs"]
mod pure_diff_common;
use pure_diff_common::{binary, failing, list, num, nums, opt, outcome, run, take_list, take_pairs, test, unary};
use std::cell::RefCell;
use std::rc::Rc;
use uncode_level2::iterator::Iter;
use uncode_level2::lens::Lens;
use uncode_level2::list::List;
use uncode_level2::matcher::{Matcher, Pat};
use uncode_level2::transformer::Transformer;
use uncode_level2::validator::{Rule, Validator};
use uncode_level2::{batch, lens, option, result, validator};

/// A result as it is written on a case line: `ok:<number>` or `err:<text>`.
fn to_res(s: &str) -> Result<i64, String> {
    match s.split_once(':') {
        Some(("ok", v)) => Ok(num(v)),
        Some((_, e)) => Err(e.to_string()),
        None => Err("unreadable".to_string()),
    }
}

/// What a handler of try-catch does with the text of an error.
fn handle(s: &str, e: String) -> Result<i64, String> {
    match s.split_once(':') {
        Some(("recover", k)) => Ok(num(k)),
        None if s == "len" => Ok(e.len() as i64),
        _ => Err(format!("w{e}")),
    }
}

fn to_opt(s: &str) -> Option<i64> {
    if s == "none" {
        None
    } else {
        Some(num(s))
    }
}

type Two = (i64, i64);

fn pair_lens(which: &str) -> Lens<Two, i64> {
    if which == "fst" {
        Lens::new(|s: &Two| s.0, |s: &Two, a| (a, s.1))
    } else {
        Lens::new(|s: &Two| s.1, |s: &Two, a| (s.0, a))
    }
}

fn outer_lens() -> Lens<(Two, i64), Two> {
    Lens::new(|s: &(Two, i64)| s.0, |s: &(Two, i64), a| (a, s.1))
}

/// The validator of one rule: the value back, or the rule's message.
fn of_rule(p: &str, m: &str) -> Validator<i64, String> {
    let (p, m) = (test(p), m.to_string());
    Box::new(move |x| if p(x) { Ok(x) } else { Err(vec![m.clone()]) })
}

fn rules(pairs: &[(&str, &str)]) -> Vec<Rule<i64, String>> {
    pairs
        .iter()
        .map(|(p, m)| {
            let (p, m) = (test(p), m.to_string());
            Rule::new(move |x: &i64| p(*x), move |_: &i64| m.clone())
        })
        .collect()
}

fn checked(r: Result<i64, Vec<String>>) -> String {
    match r {
        Ok(v) => format!("ok:{v}"),
        Err(errors) => format!("err:{}", list(&errors)),
    }
}

fn lists(xs: &[Vec<i64>]) -> String {
    list(&xs.iter().map(|c| list(c)).collect::<Vec<_>>())
}

fn answer(key: &str, w: &[&str]) -> Option<String> {
    Some(match key {
        "result isOk" => result::is_ok(&to_res(w[0])).to_string(),
        "result map" => outcome(result::map(to_res(w[0]), unary(w[1]))),
        "result mapErr" => outcome(result::map_err(to_res(w[0]), |e| format!("x{e}"))),
        "result flatMap" => outcome(result::flat_map(to_res(w[0]), failing(w[1]))),
        "result flatMapErr" => outcome(result::flat_map_err(to_res(w[0]), |e| handle(w[1], e))),
        "result fold" => result::fold(to_res(w[0]), |e| e.len() as i64, unary(w[1])).to_string(),
        "result unwrapOr" => result::unwrap_or(to_res(w[0]), num(w[1])).to_string(),
        "result all" => outcome(result::all(take_list(w).0.iter().map(|r| to_res(r))).map(|v| list(&v))),
        "option map" => opt(&option::map(to_opt(w[0]), unary(w[1]))),
        "option flatMap" => {
            let (p, f) = (test(w[1]), unary(w[2]));
            opt(&option::flat_map(to_opt(w[0]), |x| if p(x) { Some(f(x)) } else { None }))
        }
        "option filter" => {
            let p = test(w[1]);
            opt(&option::filter(to_opt(w[0]), |x: &i64| p(*x)))
        }
        "option unwrapOr" => option::unwrap_or(to_opt(w[0]), num(w[1])).to_string(),
        "option fold" => option::fold(to_opt(w[0]), || num(w[1]), unary(w[2])).to_string(),
        "option equals" => option::equals(&to_opt(w[0]), &to_opt(w[1])).to_string(),
        "option nullable" => {
            let o = option::from_nullable(to_opt(w[0]));
            format!("{} {}", option::is_some(&o), opt(&option::to_nullable(o)))
        }
        "list append" => {
            let (a, r) = take_list(w);
            list(&List::from_vec(nums(a)).append(&List::from_vec(nums(take_list(r).0))).to_vec())
        }
        "list reverse" => list(&List::from_vec(nums(take_list(w).0)).reverse().to_vec()),
        "list map" => {
            let f = unary(w[0]);
            list(&List::from_vec(nums(take_list(&w[1..]).0)).map(|x| f(*x)).to_vec())
        }
        "list filter" => {
            let p = test(w[0]);
            list(&List::from_vec(nums(take_list(&w[1..]).0)).filter(|x| p(*x)).to_vec())
        }
        "list fold" => {
            let f = binary(w[0]);
            List::from_vec(nums(take_list(&w[2..]).0)).fold(num(w[1]), |acc, x| f(acc, *x)).to_string()
        }
        "list length" => List::from_vec(nums(take_list(w).0)).length().to_string(),
        "list equals" => {
            let (a, r) = take_list(w);
            List::from_vec(nums(a)).equals_by(&List::from_vec(nums(take_list(r).0)), |x, y| x == y).to_string()
        }
        "iterator walk" => {
            let (xs, asks) = take_list(w);
            let mut it = Iter::new(nums(xs));
            let said: Vec<String> = asks
                .iter()
                .map(|a| match *a {
                    "h" => it.has_next().to_string(),
                    "n" => opt(&it.next().ok()),
                    "r" => {
                        it.reset();
                        "r".to_string()
                    }
                    _ => list(&it.to_list()),
                })
                .collect();
            said.join(" ")
        }
        "lens get" => pair_lens(w[0]).get(&(num(w[1]), num(w[2]))).to_string(),
        "lens set" => {
            let r = pair_lens(w[0]).set(&(num(w[2]), num(w[3])), num(w[1]));
            list(&[r.0, r.1])
        }
        "lens modify" => {
            let r = pair_lens(w[0]).modify(&(num(w[2]), num(w[3])), unary(w[1]));
            list(&[r.0, r.1])
        }
        "lens compGet" => outer_lens().compose(&pair_lens(w[0])).get(&((num(w[1]), num(w[2])), num(w[3]))).to_string(),
        "lens compSet" => {
            let r = outer_lens().compose(&pair_lens(w[0])).set(&((num(w[2]), num(w[3])), num(w[4])), num(w[1]));
            list(&[r.0 .0, r.0 .1, r.1])
        }
        "lens atGet" => opt(&lens::at::<i64>(num(w[0]) as usize).get(&nums(take_list(&w[1..]).0))),
        "lens atSet" => list(&lens::at::<i64>(num(w[0]) as usize).set(&nums(take_list(&w[2..]).0), Some(num(w[1])))),
        "matcher match" => {
            let (cases, r) = take_pairs(w);
            let mut m: Matcher<i64, i64> = Matcher::new();
            for (p, f) in cases {
                let f = unary(f);
                let pat = match p.strip_prefix("v:") {
                    Some(k) => Pat::Value(num(k)),
                    None => {
                        let p = test(p);
                        Pat::test(move |x: &i64| p(*x))
                    }
                };
                m = m.when(pat, move |x: &i64| f(*x));
            }
            if r[0] == "none" {
                opt(&m.build()(&num(r[1])))
            } else {
                let d = unary(r[0]);
                m.otherwise(move |x: &i64| d(*x))(&num(r[1])).to_string()
            }
        }
        "transformer run" | "transformer tapped" => {
            let (steps, r) = take_list(w);
            let seen: Rc<RefCell<Vec<Vec<i64>>>> = Rc::new(RefCell::new(Vec::new()));
            let mut t: Transformer<i64> = Transformer::new();
            for s in steps {
                t = match s.split_once(':') {
                    Some(("m", f)) => t.map(unary(f)),
                    Some((_, p)) => {
                        let p = test(p);
                        t.filter(move |x: &i64| p(*x))
                    }
                    None => {
                        let seen = Rc::clone(&seen);
                        t.tap(move |now: &[i64]| seen.borrow_mut().push(now.to_vec()))
                    }
                };
            }
            let out = t.run(&nums(take_list(r).0));
            if key == "transformer run" {
                list(&out)
            } else {
                format!("{} {}", list(&out), lists(&seen.borrow()))
            }
        }
        "validator validate" => {
            let (pairs, r) = take_pairs(w);
            let validators: Vec<Validator<i64, String>> = pairs.iter().map(|(p, m)| of_rule(p, m)).collect();
            checked(validator::validate(&validators, num(r[0])))
        }
        "validator all" => {
            let (pairs, r) = take_pairs(w);
            checked(validator::validate_all(&rules(&pairs), num(r[0])))
        }
        "validator or" => checked(validator::or(of_rule(w[0], w[1]), of_rule(w[2], w[3]))(num(w[4]))),
        "validator map" => checked(validator::map(of_rule(w[0], w[1]), unary(w[2]))(num(w[3]))),
        "batch chunk" => lists(&batch::batch(&nums(take_list(&w[1..]).0), num(w[0]) as usize)),
        "batch run" => {
            let (bad, mut calls) = (num(w[1]), 0);
            let r = batch::batch_by(&nums(take_list(&w[2..]).0), num(w[0]) as usize, |c: Vec<i64>| {
                calls += 1;
                if c.contains(&bad) {
                    Err("boom".to_string())
                } else {
                    Ok(c.iter().sum::<i64>())
                }
            });
            format!("{calls} {}", outcome(r.map(|v| list(&v))))
        }
        _ => return None,
    })
}

fn main() {
    run(answer);
}
