//! The Rust chain on the cases of scripts/chain_diff.py, each a line `values ; entries ; edits ; harm`: the
//! values as tokens, an edit as in proofs/lean/diff/ChainDiff.lean, which says what each letter does. The harm is
//! a link with a part missing or a chain that is no list: Rust's types hold neither, so it is not read here.
use std::io::{self, BufRead};
use uncode_level0::hash::hash;
use uncode_level0::is_type::Value;
use uncode_level1::chain::{append, build, entries, first_broken, genesis, head, seal_of, verify, Link};

/// Take one value off the front of the tokens.
fn read<'a>(ts: &mut impl Iterator<Item = &'a str>) -> Value {
    let (tag, rest) = ts.next().expect("a token").split_at(1);
    let count = || rest.parse::<usize>().expect("a count");
    match tag {
        "n" => Value::Nothing,
        "t" => Value::Bool(true),
        "f" => Value::Bool(false),
        "F" => Value::Function,
        "i" => Value::Number(rest.parse().expect("a number")),
        "d" => Value::Number(f64::from_bits(u64::from_str_radix(rest, 16).expect("hex"))),
        "s" => Value::Str(text(rest)),
        "l" => Value::List((0..count()).map(|_| read(ts)).collect()),
        "o" => Value::Object((0..count()).map(|_| (text(&ts.next().expect("a key")[1..]), read(ts))).collect()),
        _ => (0..count()).fold(read(ts), |v, _| Value::List(vec![v])),
    }
}

fn text(hex: &str) -> String {
    let bytes = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).expect("hex")).collect();
    String::from_utf8(bytes).expect("UTF-8")
}

/// Another text in the place of the seal `old`: the seal of link j or, counting on past the last link, five texts
/// more (`other` in ChainDiff.lean).
fn other(c: &[Link], old: &str, j: usize) -> String {
    let cut = &old[..old.len().saturating_sub(1)];
    let more = [genesis(), String::new(), old.to_uppercase(), cut.to_string(), format!("{cut}x")];
    c.get(j).map_or_else(|| more[j - c.len()].clone(), |l| l.seal.clone())
}

fn change(c: &[Link], v: &[Value], kind: &str, i: usize, j: usize) -> Result<Vec<Link>, String> {
    if kind == "a" {
        return append(c, v[j].clone());
    }
    let mut out = c.to_vec();
    if i >= c.len() {
        return Ok(out);
    }
    match kind {
        "e" => out[i].entry = v[j].clone(),
        "f" => out[i] = Link { entry: v[j].clone(), prev: c[i].prev.clone(), seal: seal_of(&c[i].prev, &v[j])? },
        "r" => {
            out.truncate(i);
            out = append(&out, v[j].clone())?;
            for e in entries(&c[i + 1..]) {
                out = append(&out, e)?;
            }
        }
        "p" => {
            let prev = other(c, &c[i].prev, j);
            out[i] = Link { entry: c[i].entry.clone(), seal: seal_of(&prev, &c[i].entry)?, prev };
        }
        "q" => out[i].prev = other(c, &c[i].prev, j),
        "s" => out[i].seal = other(c, &c[i].seal, j),
        "x" => drop(out.drain(i..(i + j).min(c.len()))),
        "w" => out.swap(i, j),
        _ => out.insert(i, c[j].clone()),
    }
    Ok(out)
}

fn short(s: &str) -> &str {
    s.get(..8).unwrap_or(s)
}

fn commas(xs: Vec<String>) -> String {
    if xs.is_empty() { "-".to_string() } else { xs.join(",") }
}

fn shown(mark: &str, c: &[Link]) -> String {
    let es = entries(c);
    let broken = first_broken(c).map_or("-1".to_string(), |i| i.to_string());
    let verdict = if verify(c) { "valid" } else { "broken" };
    let rebuilt = build(&es).map_or("none".to_string(), |b| head(&b));
    let prints = es.iter().map(|e| hash(e).map_or("none".to_string(), |h| short(&h).to_string())).collect();
    let seals = c.iter().map(|l| format!("{}/{}", short(&l.prev), short(&l.seal))).collect();
    format!("{mark}{broken} {verdict} {} {rebuilt} {} {}", head(c), commas(prints), commas(seals))
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("a line");
        let parts: Vec<&str> = line.split(';').collect();
        let v: Vec<Value> = parts[0].split(',').map(|t| read(&mut t.split_whitespace())).collect();
        let xs: Vec<Value> = parts[1].split_whitespace().map(|x| v[x.parse::<usize>().expect("an entry")].clone()).collect();
        let mut chains = vec![("", build(&xs).expect("every entry has a seal"))];
        for e in parts[2].split_whitespace() {
            let n: Vec<usize> = e[1..].split(':').map(|w| w.parse().expect("a number")).collect();
            let from = &chains[n[0]].1;
            let next = change(from, &v, &e[..1], n[1], n[2]).map_or_else(|_| ("!", from.clone()), |c| ("", c));
            chains.push(next);
        }
        println!("{}", chains.iter().map(|(mark, c)| shown(mark, c)).collect::<Vec<_>>().join(" | "));
    }
}
