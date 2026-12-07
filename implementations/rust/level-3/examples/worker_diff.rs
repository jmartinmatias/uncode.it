//! Rust worker model (`worker::Worker`) on the cases of scripts/worker_diff.py, one per line in the
//! Lean driver's form: "<limit> ; <events>", an event `start`, `stop`, `kill`, `s<task>` (submit),
//! `ok` or `fail` (a running task ends). As the Lean driver does, `begin` is applied limit + 1
//! times after every event. Prints, for each event,
//! "<status>/<waiting>/<running>/<completed>/<failed>/<rejected>"; a killed worker is shown as
//! `stopped`, as the code reports it.
use std::io::{self, BufRead, Write};
use uncode_level3::worker::{Event, Status, Worker};

fn main() {
    let out = io::stdout();
    let mut out = out.lock();
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let (head, events) = line.split_once(';').expect("a case");
        let limit: usize = head.trim().parse().expect("a limit");
        let mut w: Worker<u64> = Worker::new();
        let mut answers = Vec::new();
        for e in events.split_whitespace() {
            let event = match e {
                "start" => Event::Start,
                "stop" => Event::Stop,
                "kill" => Event::Kill,
                "ok" => Event::Finish(true),
                "fail" => Event::Finish(false),
                _ => Event::Submit(e[1..].parse().expect("a task")),
            };
            w = w.step(limit, event);
            for _ in 0..=limit {
                w = w.step(limit, Event::Begin);
            }
            let status = match w.status {
                Status::Idle => "idle",
                Status::Running => "running",
                Status::Stopping => "stopping",
                Status::Stopped | Status::Killed => "stopped",
            };
            answers.push(format!("{status}/{}/{}/{}/{}/{}", w.queue.len(), w.active, w.completed, w.failed, w.rejected));
        }
        writeln!(out, "{}", answers.join(" ")).expect("write");
    }
}
