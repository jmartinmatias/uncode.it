//! Rust keeper lock model (`Disk::step`) on the schedules of scripts/lock_diff.py: one per line, a
//! word of `a` and `b`. Prints, per step, `file,lock,placeA,placeB,copyA,copyB` as the Lean driver does.
use std::io::{self, BufRead, Write};
use uncode_level4::keeper::{Disk, Pc};

fn place(p: Pc) -> u8 {
    match p {
        Pc::Idle => 0,
        Pc::Locked => 1,
        Pc::Loaded => 2,
        Pc::Finished => 3,
    }
}

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let mut d = Disk::default();
        let mut answers = Vec::new();
        for c in line.expect("a line").chars().filter(|c| *c == 'a' || *c == 'b') {
            d = d.step(if c == 'a' { 0 } else { 1 });
            let lock = match d.lock {
                None => "-",
                Some(0) => "a",
                Some(_) => "b",
            };
            answers.push(format!("{},{},{},{},{},{}", d.file, lock, place(d.pc[0]), place(d.pc[1]), d.copy[0], d.copy[1]));
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
