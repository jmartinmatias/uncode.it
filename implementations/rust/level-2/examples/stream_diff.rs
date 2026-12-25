//! The Rust stream on the cases of scripts/stream_diff.py, one per line in the Lean driver's form (its
//! words are explained in proofs/lean/diff/StreamDiff.lean). Prints one answer a line.
use std::cell::{Cell, RefCell};
use std::io::{self, BufRead};
use std::panic::{catch_unwind, panic_any, resume_unwind, set_hook, take_hook, AssertUnwindSafe};
use std::rc::Rc;
use uncode_level2::stream::Stream;

/// A number, or a pair that zip made.
#[derive(Clone)]
enum V {
    Num(i64),
    Pair(Box<V>, Box<V>),
}

impl V {
    fn total(&self) -> i64 {
        match self {
            V::Num(x) => *x,
            V::Pair(a, b) => a.total() + b.total(),
        }
    }
    fn each(&self, f: &dyn Fn(i64) -> i64) -> V {
        match self {
            V::Num(x) => V::Num(f(*x)),
            V::Pair(a, b) => V::Pair(Box::new(a.each(f)), Box::new(b.each(f))),
        }
    }
    fn show(&self) -> String {
        match self {
            V::Num(x) => x.to_string(),
            V::Pair(a, b) => format!("({}:{})", a.show(), b.show()),
        }
    }
}

fn num<T: std::str::FromStr>(w: &str) -> T {
    w.parse().ok().expect("a number")
}

fn numbers(w: &str) -> Vec<i64> {
    w[1..].split(',').filter(|x| !x.is_empty()).map(num).collect()
}

fn function(w: &str) -> impl Fn(&V) -> V + 'static {
    let (kind, k) = (w.as_bytes()[0], numbers(w));
    move |v| match kind {
        b's' => V::Num(v.total()),
        b'a' => v.each(&|x| x + k[0]),
        b'x' => v.each(&|x| x * k[0]),
        b'k' => v.each(&|x| (x * k[0] + k[1]).rem_euclid(k[2])),
        _ => v.clone(),
    }
}

fn test(w: &str) -> impl Fn(&V) -> bool + 'static {
    let (kind, k) = (w.as_bytes()[0], numbers(w));
    move |v| match kind {
        b'm' => v.total().rem_euclid(k[0]) == k[1],
        b'g' => v.total() > k[0],
        _ => kind == b'y',
    }
}

fn show_all(vs: &[V]) -> String {
    if vs.is_empty() { "-".into() } else { vs.iter().map(V::show).collect::<Vec<_>>().join(",") }
}

/// What a function of the case panics with when it is called once too often.
struct Stop;

/// How often a function was called in this read, and at which call it panics (0: at none).
#[derive(Clone, Default)]
struct Count(Rc<(Cell<usize>, Cell<usize>)>);

impl Count {
    fn get(&self) -> usize {
        self.0 .0.get()
    }
    fn reset(&self) {
        self.0 .0.set(0);
        self.0 .1.set(0);
    }
    fn stop_at(&self, k: usize) {
        self.0 .1.set(k);
    }
    fn call(&self) {
        let (n, at) = (self.get() + 1, self.0 .1.get());
        self.0 .0.set(n);
        if n > 5000 {
            panic!("a read does not end");
        }
        if at > 0 && n >= at {
            panic_any(Stop);
        }
    }
}

fn counted<R>(count: &Count, f: impl Fn(&V) -> R + 'static) -> impl Fn(&V) -> R + 'static {
    let count = count.clone();
    move |v| {
        count.call();
        f(v)
    }
}

fn zip(a: &Stream<V>, b: &Stream<V>) -> Stream<V> {
    a.zip(b).map(|(a, b)| V::Pair(Box::new(a), Box::new(b)))
}

fn map(s: &Stream<V>, count: &Count, w: &str) -> Stream<V> {
    let f = counted(count, function(w));
    s.map(move |v| f(&v))
}

/// The stream of a read, how many to take, and what came out, also when the read is stopped.
struct Read {
    s: Stream<V>,
    n: usize,
    got: Rc<RefCell<Vec<V>>>,
    /// The function that panics, and at which call.
    stop: Option<(Count, usize)>,
    /// For a filter: the calls of its test, and those of the map or second test after it.
    looked: Vec<Count>,
}

fn reader(s: Stream<V>, n: usize, stop: Option<(Count, usize)>, looked: Vec<Count>) -> Read {
    let got = Rc::new(RefCell::new(vec![]));
    let out = Rc::clone(&got);
    let s = match stop {
        None => s,
        Some(_) => s.map(move |v: V| {
            out.borrow_mut().push(v.clone());
            v
        }),
    };
    Read { s, n, got, stop, looked }
}

fn one(line: &str) -> String {
    let (streams, reads) = line.split_once('|').expect("a case");
    let mut made: Vec<Stream<V>> = vec![];
    let mut counts: Vec<(bool, Count)> = vec![]; // for each stream: are its calls shown, and how many
    for text in streams.split(';') {
        let w: Vec<&str> = text.split_whitespace().collect();
        let count = Count::default();
        let below = |i: usize| &made[num::<usize>(w[i])];
        let s = match w[0] {
            "r" => Stream::repeat(V::Num(num(w[1]))),
            "m" => map(below(1), &count, w[2]),
            "s" => below(1).skip(num(w[2])),
            "z" => zip(below(1), below(2)),
            _ => Stream::iterate(V::Num(num(w[1])), counted(&count, function(w[2]))),
        };
        made.push(s);
        counts.push((w[0] == "i" || w[0] == "m", count));
    }
    let calls = || {
        let shown: Vec<String> = counts.iter().filter(|(shown, _)| *shown).map(|(_, n)| n.get().to_string()).collect();
        if shown.is_empty() { "-".to_string() } else { shown.join(".") }
    };
    let mut out = vec![calls()];
    let mut read: Option<Read> = None;
    for text in reads.split(';') {
        let w: Vec<&str> = text.split_whitespace().collect();
        counts.iter().map(|(_, n)| n).chain(read.iter().flat_map(|r| &r.looked)).for_each(Count::reset);
        match w[0] {
            "t" => read = Some(reader(made[num::<usize>(w[1])].clone(), num(w[2]), None, vec![])),
            "b" => {
                let stop = (counts[num::<usize>(w[3])].1.clone(), num(w[4]));
                read = Some(reader(made[num::<usize>(w[1])].clone(), num(w[2]), Some(stop), vec![]));
            }
            "f" => {
                let (tested, stepped, arg) = (Count::default(), Count::default(), &w[5][1..]);
                let s = made[num::<usize>(w[1])].filter(counted(&tested, test(w[2])));
                let s = match &w[5][..1] {
                    "s" => s.skip(num(arg)),
                    "m" => map(&s, &stepped, arg),
                    "q" => s.filter(counted(&stepped, test(arg))),
                    "z" => zip(&s, &made[num::<usize>(arg)]),
                    _ => s,
                };
                let shown = if w[5].starts_with(['m', 'q']) { vec![tested.clone(), stepped] } else { vec![tested.clone()] };
                read = Some(reader(s, num(w[4]), Some((tested, num::<usize>(w[3]) + 1)), shown));
            }
            _ => {}
        }
        let r = read.as_ref().expect("a read before `again`");
        r.got.borrow_mut().clear();
        if let Some((count, at)) = &r.stop {
            count.stop_at(*at);
        }
        let (mut answer, whole) = match catch_unwind(AssertUnwindSafe(|| r.s.take(r.n))) {
            Ok(xs) => (show_all(&xs), true),
            Err(e) if e.is::<Stop>() => (show_all(&r.got.borrow()) + "!", false),
            Err(e) => resume_unwind(e),
        };
        if whole || !r.looked.is_empty() {
            answer += &format!(";{}", calls());
        }
        r.looked.iter().for_each(|n| answer += &format!(";{}", n.get()));
        out.push(answer);
    }
    out.join(" | ")
}

fn main() {
    let say = take_hook();
    set_hook(Box::new(move |info| {
        if !info.payload().is::<Stop>() {
            say(info) // a stop is part of the case and is not printed
        }
    }));
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        println!("{}", catch_unwind(|| one(&line)).unwrap_or_else(|e| {
            eprintln!("the case: {line}");
            resume_unwind(e)
        }));
    }
}
