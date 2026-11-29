//! api-client: retries, the circuit breaker, joining a URL (specs/level-3/api-client/SPEC.md).
//! Proofs: the `apiclient` section of `proofs/lean/Uncode/Level3.lean`. This is the model they are
//! about: a call is tried up to `retries + 1` times; a success or a client error ends it, a
//! transient failure is tried again; the breaker (on when `k > 0`) counts transient failures in a
//! row and refuses a try once there are `k`.

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Out {
    Ok,
    C4,
    S5,
    Net,
    Tmo,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Outcome {
    Ok,
    Client,
    Failed(Out),
    Refused,
}

/// One call: (result, failures in a row after it, tries that reached the service).
pub fn call(k: u32, retries: u32, mut f: u32, outs: &mut Vec<Out>) -> (Outcome, u32, u32) {
    let mut tries = 0;
    for left in (0..=retries).rev() {
        if k > 0 && k <= f {
            return (Outcome::Refused, f, tries);
        }
        tries += 1;
        let o = if outs.is_empty() { Out::Ok } else { outs.remove(0) };
        match o {
            Out::Ok => return (Outcome::Ok, 0, tries),
            Out::C4 => return (Outcome::Client, 0, tries),
            _ => {
                f += 1;
                if left == 0 {
                    return (Outcome::Failed(o), f, tries);
                }
            }
        }
    }
    unreachable!()
}

/// The base without its trailing slashes, one slash, the path without its leading ones.
pub fn join(base: &str, path: &str) -> String {
    format!("{}/{}", base.trim_end_matches('/'), path.trim_start_matches('/'))
}

#[cfg(test)]
mod tests {
    use super::*;
    const ALL: [Out; 5] = [Out::Ok, Out::C4, Out::S5, Out::Net, Out::Tmo];

    fn outs(code: u32, n: u32) -> Vec<Out> {
        (0..n).map(|i| ALL[(code / 5u32.pow(i) % 5) as usize]).collect()
    }

    #[test]
    fn the_rules_hold_for_every_short_answer_list() {
        for n in 0..=5u32 {
            for code in 0..5u32.pow(n) {
                for k in 0..=3u32 {
                    for retries in 0..=3u32 {
                        for f in 0..=3u32 {
                            let given = outs(code, n);
                            let mut left = given.clone();
                            let (r, f2, tries) = call(k, retries, f, &mut left);
                            // api_tries_bounded
                            assert!(tries <= retries + 1);
                            // api_open_refuses
                            if k > 0 && k <= f {
                                assert_eq!((r, f2, tries, &left), (Outcome::Refused, f, 0, &given));
                            }
                            // api_no_retry_on_client_error
                            if !(k > 0 && k <= f) && given.first() == Some(&Out::C4) {
                                assert_eq!((r, f2, tries), (Outcome::Client, 0, 1));
                            }
                            // api_failure_counts_every_try
                            if let Outcome::Failed(_) = r {
                                assert_eq!(f2, f + tries);
                            }
                            // api_retry_until_success
                            if let Some(p) = given.iter().position(|o| *o == Out::Ok) {
                                let bad = &given[..p];
                                if bad.iter().all(|o| matches!(o, Out::S5 | Out::Net | Out::Tmo))
                                    && p as u32 <= retries
                                    && (k == 0 || f + (p as u32) < k)
                                {
                                    assert_eq!((r, f2, tries), (Outcome::Ok, 0, p as u32 + 1));
                                }
                            }
                        }
                    }
                }
            }
        }
        // api_join_one_slash, api_join_keeps_the_path
        for (b, p) in [("http://h", "x"), ("http://h///", "//x/y"), ("http://h/", "")] {
            let j = join(b, p);
            assert_eq!(j, join(&format!("{b}//"), &format!("///{p}")));
            assert!(j.ends_with(&format!("/{}", p.trim_start_matches('/'))));
        }
    }
}
