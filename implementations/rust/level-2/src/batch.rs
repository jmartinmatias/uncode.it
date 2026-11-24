//! batch: cut a list into chunks, and work on the chunks one at a time
//! (specs/level-2/batch/SPEC.md). Proofs: the `batch` section of
//! `proofs/lean/Uncode/Level2.lean`. They are about a model; this code is that model and is
//! tested against the rules.

/// Chunks of at most `size` items, in order. Every chunk is a new `Vec`. A size of 0 counts as 1.
pub fn batch<T: Clone>(items: &[T], size: usize) -> Vec<Vec<T>> {
    items.chunks(size.max(1)).map(|c| c.to_vec()).collect()
}

/// The first `n` items, or all of them when there are fewer.
pub fn take<T: Clone>(items: &[T], n: usize) -> Vec<T> {
    items[..n.min(items.len())].to_vec()
}

/// Work on the chunks one at a time. Gives every result in chunk order, or the first error; after
/// a failure the work is not called again.
pub fn batch_by<T: Clone, U, E>(
    items: &[T],
    size: usize,
    mut work: impl FnMut(Vec<T>) -> Result<U, E>,
) -> Result<Vec<U>, E> {
    let mut out = Vec::new();
    for chunk in batch(items, size) {
        out.push(work(chunk)?);
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn spec_examples() {
        let ten: Vec<u32> = (1..=10).collect();
        assert_eq!(batch(&ten, 3), vec![vec![1, 2, 3], vec![4, 5, 6], vec![7, 8, 9], vec![10]]);
        assert_eq!(take(&[1, 2, 3, 4, 5], 2), vec![1, 2]);
        assert_eq!(batch::<u32>(&[], 3), Vec::<Vec<u32>>::new());
        assert_eq!(batch(&[42], 5), vec![vec![42]]);
    }

    // Rules proved in Lean, about a model. These tests hold this code to them.
    #[test]
    fn rules_of_the_chunks() {
        for length in 0..=40usize {
            let items: Vec<usize> = (0..length).collect();
            for size in 1..=45usize {
                let cs = batch(&items, size);
                assert_eq!(cs.concat(), items); // batch_loses_nothing
                assert_eq!(cs.len(), (length + size - 1) / size); // batch_number_of_chunks
                for (k, c) in cs.iter().enumerate() {
                    assert!(!c.is_empty() && c.len() <= size); // none empty, none too big
                    assert_eq!(c[0], k * size); // batch_kth_chunk
                    if k + 1 < cs.len() {
                        assert_eq!(c.len(), size); // batch_all_but_the_last_are_full
                    }
                }
                if length > 0 && length <= size {
                    assert_eq!(cs, vec![items.clone()]); // batch_that_fits_is_one_chunk
                }
            }
        }
    }

    #[test]
    fn take_is_the_start() {
        let items = [1, 2, 3, 4, 5];
        for n in 0..9 {
            assert_eq!(take(&items, n), items[..n.min(5)].to_vec());
        }
    }

    #[test]
    fn stops_at_the_first_failure() {
        let items: Vec<usize> = (0..10).collect();
        for fail_at in 0..5 {
            let mut called = Vec::new();
            let out = batch_by(&items, 2, |c| {
                called.push(c[0]);
                if called.len() - 1 == fail_at { Err("boom") } else { Ok(c.len()) }
            });
            assert_eq!(out, Err("boom"));
            assert_eq!(called, (0..=fail_at).map(|k| k * 2).collect::<Vec<_>>());
        }
        let mut calls = 0;
        let out: Result<Vec<usize>, ()> = batch_by(&[1, 2, 3, 4, 5], 2, |c| { calls += 1; Ok(c.iter().sum()) });
        assert_eq!((out, calls), (Ok(vec![3, 7, 5]), 3)); // batch_all_succeed
    }
}
