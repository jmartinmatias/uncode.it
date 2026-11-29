//! Level −1 substrate probe: what uncode needs from Rust, and the facts where it differs.
//! See specs/level-neg1/SUBSTRATE.md.

use std::collections::HashMap;
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

#[test]
fn c1_function_values() {
    fn twice(f: impl Fn(i32) -> i32) -> impl Fn(i32) -> i32 {
        move |x| f(f(x))
    }
    let fs: Vec<Box<dyn Fn(i32) -> i32>> = vec![Box::new(twice(|x| x + 1))];
    assert_eq!(fs[0](1), 3);
}

#[test]
fn c2_closures_keep_their_variables() {
    let make = |v: i32| move || v;
    let (a, b) = (make(1), make(2));
    assert_eq!((a(), b()), (1, 2));
}

fn depth(n: u64) -> u64 {
    if n == 0 {
        0
    } else {
        1 + depth(n - 1)
    }
}

#[test]
fn c3_recursion_at_least_500_deep() {
    assert_eq!(depth(500), 500);
}

#[test]
fn c3_recursion_depth_depends_on_the_stack_size() {
    // Rust does not grow the stack: depth is bounded by the thread's stack (2 MB for spawned
    // threads by default). A 64 MB thread reaches a million levels.
    let h = thread::Builder::new()
        .stack_size(64 * 1024 * 1024)
        .spawn(|| depth(1_000_000))
        .unwrap();
    assert_eq!(h.join().unwrap(), 1_000_000);
}

#[test]
fn c4_short_circuit() {
    let mut ran = false;
    let mut second = || {
        ran = true;
        true
    };
    let r1 = false && second();
    let r2 = true || second();
    assert!(!r1 && r2 && !ran);
}

#[test]
fn c5_errors_propagate() {
    fn deep(n: u32) -> Result<u32, String> {
        if n == 0 {
            return Err("deep".into());
        }
        deep(n - 1)?;
        Ok(n)
    }
    assert_eq!(deep(50), Err("deep".to_string()));
    assert!(std::panic::catch_unwind(|| panic!("deep")).is_err());
}

#[test]
fn c6_concurrency() {
    let (tx, rx) = mpsc::channel();
    let tx2 = tx.clone();
    thread::spawn(move || {
        // A wide margin: on a busy machine the other thread can take longer than 30 ms to start.
        thread::sleep(Duration::from_millis(400));
        tx.send("slow").unwrap();
    });
    thread::spawn(move || tx2.send("fast").unwrap());
    assert_eq!(rx.recv().unwrap(), "fast");
    assert_eq!(rx.recv().unwrap(), "slow");
}

#[test]
#[allow(clippy::vec_init_then_push)] // the pushes one by one are what is shown
fn c7_ordered_lists() {
    let mut xs = Vec::new();
    xs.push(3);
    xs.push(1);
    xs.push(2);
    assert_eq!(xs, vec![3, 1, 2]);
}

// Facts that differ between languages (a change here means the spec table needs updating)

#[test]
fn c8_hashmap_key_order_is_not_insertion_order() {
    // Each HashMap gets its own random seed, so key order differs between maps and runs.
    let mut orders = std::collections::HashSet::new();
    for _ in 0..50 {
        let m: HashMap<&str, i32> = [("a", 1), ("b", 2), ("c", 3), ("d", 4), ("e", 5)]
            .into_iter()
            .collect();
        orders.insert(m.keys().copied().collect::<String>());
    }
    assert!(orders.len() > 1, "expected more than one key order");
}

#[test]
fn c9a_integers_overflow_is_checked_or_wrapping_by_choice() {
    // Plain + panics on overflow in debug builds and wraps in release builds; the explicit
    // methods make the choice visible and are the same in both.
    assert_eq!(i64::MAX.checked_add(1), None);
    assert_eq!(i64::MAX.wrapping_add(1), i64::MIN);
    assert_eq!(i128::MAX.checked_add(1), None);
}

#[test]
fn c9b_nan_is_not_equal_to_itself() {
    let n = f64::NAN;
    #[allow(clippy::eq_op)]
    let same = n == n;
    assert!(!same);
}

#[test]
fn c9c_negative_zero_equals_zero() {
    assert_eq!(0.0f64, -0.0f64);
}

#[test]
fn c9d_float_rounding_at_run_time() {
    let (a, b) = (std::hint::black_box(0.1f64), std::hint::black_box(0.2f64));
    assert_ne!(a + b, 0.3);
}

#[test]
fn c10_text_compares_bytes_which_is_code_point_order() {
    assert!("\u{FF61}" < "😀");
    assert_eq!("😀".len(), 4);
    assert_eq!("😀".chars().count(), 1);
}

// Contracts 11 and 12, added 22 Nov 2026 for the governance column

#[test]
fn c11a_monotonic_clock_never_goes_backwards() {
    let a = std::time::Instant::now();
    let mut b = a;
    for _ in 0..1000 {
        b = std::time::Instant::now();
    }
    assert!(b >= a);
}

#[test]
fn c11b_wall_time_since_the_epoch() {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .unwrap();
    assert!(
        now.as_secs() > 1_767_225_600,
        "wall time is before 1 Jan 2026"
    );
}

// Contract 12, hashing and signing: Rust's standard library provides neither SHA-256 nor HMAC.
// uncode's level 0 crate therefore carries its own SHA-256 (implementations/rust/level-0/src/hash.rs,
// checked against the published vectors); signing would need the same, or a crate.
