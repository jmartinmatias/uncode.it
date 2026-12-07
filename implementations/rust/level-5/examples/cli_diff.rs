//! Rust cli-tool model (`run`, `exit_code`) on the command lines of scripts/cli_diff.py, one per
//! line, the tokens separated by spaces, with the command tree and options of the Lean driver:
//! `a`, `a b`, `a b c`, `d`; `--v`/`-v` a flag and `--o`/`-o` with a value, for every command;
//! `--x`/`-x` a flag of `a`; `--y`/`-y` with a value, of `b`; `--r`/`-r` with a value, of `d`,
//! required; `--w`/`-w` with a value, of `b`, required. Prints `help`, `usage`, or
//! `<exit> <path> [<options>] [<arguments>]`, the options with their last value, by name.
use std::io::{self, BufRead, Write};
use uncode_level5::cli_tool::{exit_code, run, Cfg, Cmd, Opt, Out};

fn cfg() -> Cfg {
    let o = |long, flag, scope, required| Opt { long, short: long, flag, scope, required };
    Cfg {
        opts: vec![
            o("v", true, None, false),
            o("o", false, None, false),
            o("x", true, Some(0), false),
            o("y", false, Some(1), false),
            o("r", false, Some(3), true),
            o("w", false, Some(1), true),
        ],
        cmds: vec![Cmd { name: "a", parent: None }, Cmd { name: "b", parent: Some(0) }, Cmd { name: "c", parent: Some(1) }, Cmd { name: "d", parent: None }],
    }
}

fn main() {
    let c = cfg();
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let argv: Vec<&str> = line.split(' ').filter(|s| !s.is_empty()).collect();
        let res = run(&c, &argv);
        let code = exit_code(&res);
        let row = match res {
            Out::Help => "help".to_string(),
            Out::Usage => "usage".to_string(),
            Out::Ran { path, given, args } => {
                let names: Vec<&str> = path.iter().map(|&k| c.cmds[k].name).collect();
                let last: Vec<String> = (0..c.opts.len())
                    .filter_map(|o| given.iter().rev().find(|g| g.0 == o).map(|g| format!("{}={}", c.opts[o].long, g.1)))
                    .collect();
                format!("{} {} [{}] [{}]", code, names.join("."), last.join(","), args.join(","))
            }
        };
        writeln!(out, "{row}").expect("write");
    }
}
