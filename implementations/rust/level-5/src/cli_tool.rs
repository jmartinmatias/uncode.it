//! cli-tool: `--` ends the options, an unknown option is a usage error, the command is the longest
//! path, an option belongs to its command, exit codes 0, 1 and 2
//! (specs/level-5/cli-tool/SPEC.md). Proofs: the `clitool` section of
//! `proofs/lean/Uncode/Level5.lean`. This is the model they are about.

pub struct Opt {
    pub long: &'static str,
    pub short: &'static str,
    pub flag: bool,
    /// The command the option belongs to; `None`: every command.
    pub scope: Option<usize>,
    pub required: bool,
}

pub struct Cmd {
    pub name: &'static str,
    pub parent: Option<usize>,
}

pub struct Cfg {
    pub opts: Vec<Opt>,
    pub cmds: Vec<Cmd>,
}

#[derive(Debug, PartialEq)]
pub enum Out {
    Help,
    Usage,
    Ran { path: Vec<usize>, given: Vec<(usize, String)>, args: Vec<String> },
}

enum Tok {
    Word,
    Opt(usize, Option<String>),
    DashDash,
    Help,
    Unknown,
}

fn classify(c: &Cfg, s: &str) -> Tok {
    if s == "--" {
        return Tok::DashDash;
    }
    if s == "--help" || s == "-h" {
        return Tok::Help;
    }
    if let Some(rest) = s.strip_prefix("--") {
        let (name, value) = match rest.split_once('=') {
            Some((n, v)) => (n, Some(v.to_string())),
            None => (rest, None),
        };
        return c.opts.iter().position(|o| o.long == name).map_or(Tok::Unknown, |o| Tok::Opt(o, value));
    }
    if let Some(rest) = s.strip_prefix('-') {
        if !rest.is_empty() {
            return c.opts.iter().position(|o| o.short == rest).map_or(Tok::Unknown, |o| Tok::Opt(o, None));
        }
    }
    Tok::Word
}

fn child(c: &Cfg, p: Option<usize>, w: &str) -> Option<usize> {
    c.cmds.iter().position(|k| k.name == w && k.parent == p)
}

fn scoped(c: &Cfg, path: &[usize], o: usize) -> bool {
    c.opts[o].scope.is_none_or(|k| path.contains(&k))
}

pub fn run(c: &Cfg, argv: &[&str]) -> Out {
    let (mut words, mut given) = (Vec::new(), Vec::new());
    let mut after = false;
    let mut i = 0;
    while i < argv.len() {
        let s = argv[i];
        i += 1;
        if after {
            words.push(s.to_string());
            continue;
        }
        match classify(c, s) {
            Tok::DashDash => after = true,
            Tok::Help => return Out::Help,
            Tok::Unknown => return Out::Usage,
            Tok::Word => words.push(s.to_string()),
            Tok::Opt(o, Some(v)) => {
                if c.opts[o].flag {
                    return Out::Usage;
                }
                given.push((o, v));
            }
            Tok::Opt(o, None) if c.opts[o].flag => given.push((o, "true".into())),
            Tok::Opt(o, None) => {
                let Some(v) = argv.get(i) else { return Out::Usage };
                given.push((o, v.to_string()));
                i += 1;
            }
        }
    }
    let mut path = Vec::new();
    let mut j = 0;
    while j < words.len() {
        match child(c, path.last().copied(), &words[j]) {
            Some(k) => path.push(k),
            None => break,
        }
        j += 1;
    }
    if path.is_empty() {
        return Out::Usage;
    }
    let valid = given.iter().all(|(o, _)| scoped(c, &path, *o))
        && (0..c.opts.len()).all(|o| !(c.opts[o].required && scoped(c, &path, o)) || given.iter().any(|(g, _)| *g == o));
    if !valid {
        return Out::Usage;
    }
    Out::Ran { path, given, args: words[j..].to_vec() }
}

pub fn exit_code(out: &Out) -> i32 {
    match out {
        Out::Help => 0,
        Out::Usage => 2,
        Out::Ran { args, .. } => i32::from(args.iter().any(|a| a == "boom")),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cfg() -> Cfg {
        let o = |long, flag, scope, required| Opt { long, short: long, flag, scope, required };
        Cfg {
            opts: vec![o("v", true, None, false), o("o", false, None, false), o("x", true, Some(0), false), o("y", false, Some(1), false), o("r", false, Some(3), true)],
            cmds: vec![Cmd { name: "a", parent: None }, Cmd { name: "b", parent: Some(0) }, Cmd { name: "c", parent: Some(1) }, Cmd { name: "d", parent: None }],
        }
    }

    #[test]
    fn the_lines_of_the_lean_runner() {
        let c = cfg();
        let ran = |p: &[usize], g: &[(usize, &str)], a: &[&str]| Out::Ran {
            path: p.to_vec(),
            given: g.iter().map(|(o, v)| (*o, v.to_string())).collect(),
            args: a.iter().map(|s| s.to_string()).collect(),
        };
        assert_eq!(run(&c, &["a", "b", "--y=1", "-v", "q"]), ran(&[0, 1], &[(3, "1"), (0, "true")], &["q"]));
        assert_eq!(run(&c, &["d"]), Out::Usage);
        let d = run(&c, &["d", "-r", "5", "--", "-x", "boom"]);
        assert_eq!(exit_code(&d), 1);
        assert_eq!(run(&c, &["a", "--q"]), Out::Usage);
        assert_eq!(run(&c, &["--v=1", "a"]), Out::Usage);
        assert_eq!(run(&c, &["-h", "zzz", "--q"]), Out::Help);
        assert_eq!(run(&c, &["a", "-o", "-v"]), ran(&[0], &[(1, "-v")], &[]));
    }

    #[test]
    fn the_rules_hold_on_many_lines() {
        let c = cfg();
        let vocab = ["a", "b", "c", "d", "q", "boom", "--", "-v", "--o", "-x", "--y=2", "-r", "--q", "-h", "--x=1", "-"];
        for seed in 0..20000u64 {
            let line: Vec<&str> = (0..seed % 7).map(|i| vocab[((seed * 31 + i * 17) % vocab.len() as u64) as usize]).collect();
            let out = run(&c, &line);
            // cli_exit_codes
            assert_eq!(exit_code(&out) == 2, out == Out::Usage);
            if let Out::Ran { path, given, args } = &out {
                // cli_ran_is_valid
                assert!(given.iter().all(|(o, _)| scoped(&c, path, *o)));
                // cli_route_longest
                if let Some(first) = args.first() {
                    assert!(child(&c, path.last().copied(), first).is_none());
                }
            }
            // cli_after_dashdash_all_words: everything after a leading `--` is an argument
            let mut dd = vec!["--"];
            dd.extend(&line);
            if let Out::Ran { given, .. } = run(&c, &dd) {
                assert!(given.is_empty());
            }
        }
    }
}
