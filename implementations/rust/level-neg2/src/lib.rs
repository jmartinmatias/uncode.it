//! uncode.it level -2 in Rust: the one hardware fact uncode states as a contract, storage and
//! crash (specs/level-neg2/STORAGE.md). Proofs: `proofs/lean/Uncode/LevelNeg2.lean`.
//!
//! This is the model, not a disk: files with what a running program reads (`mem`) and what
//! survives a crash (`dur`), a folder as programs see it (`dir`) and as the disk holds it
//! (`disk`), the four steps of a save, and a crash. The tests run every crash moment of the save
//! and of the save with a step left out, against the rules proved in Lean.

/// What a file holds: a whole content, or anything at all (cut, mixed, empty).
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Data<C> {
    Whole(C),
    Torn,
}

/// A file: what a running program reads, and what survives a crash.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct File<C> {
    pub mem: Data<C>,
    pub dur: Data<C>,
}

/// A folder: the file at the name, the temporary file of the save in progress, and the temporary
/// files left by saves that died. Files are named by their place in `Disk::files`.
#[derive(Clone, Debug, PartialEq, Eq, Default)]
pub struct Dir {
    pub named: Option<usize>,
    pub temp: Option<usize>,
    pub left: Vec<usize>,
}

/// The disk: every file made so far, the folder as programs see it, the folder as the disk holds it.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Disk<C> {
    pub files: Vec<File<C>>,
    pub dir: Dir,
    pub disk: Dir,
}

/// One step of a program. The first four are the save. `WriteNamed` writes over the named file
/// itself, with no temporary file: it is here to show why the temporary file is needed.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Op<C> {
    Write(C),
    SyncTemp,
    Rename,
    SyncDir,
    WriteNamed(C),
}

/// A disk with one file, holding `a` at the name, and nothing else.
pub fn clean<C: Clone>(a: C) -> Disk<C> {
    let dir = Dir { named: Some(0), temp: None, left: Vec::new() };
    Disk { files: vec![File { mem: Data::Whole(a.clone()), dur: Data::Whole(a) }], dir: dir.clone(), disk: dir }
}

/// The save, as the keeper does it.
pub fn save<C>(b: C) -> Vec<Op<C>> {
    vec![Op::Write(b), Op::SyncTemp, Op::Rename, Op::SyncDir]
}

/// Sync the folder: the disk now holds the folder as programs see it. The system may also do
/// this on its own at any moment.
pub fn sync_dir<C>(mut s: Disk<C>) -> Disk<C> {
    s.disk = s.dir.clone();
    s
}

/// One step.
pub fn step<C: Clone>(mut s: Disk<C>, op: &Op<C>) -> Disk<C> {
    match op {
        Op::Write(c) => {
            s.dir.temp = Some(s.files.len());
            s.files.push(File { mem: Data::Whole(c.clone()), dur: Data::Torn });
        }
        Op::SyncTemp => {
            if let Some(f) = s.dir.temp.and_then(|j| s.files.get_mut(j)) {
                f.dur = f.mem.clone();
            }
        }
        Op::Rename => {
            if s.dir.temp.is_some() {
                s.dir.named = s.dir.temp.take();
            }
        }
        Op::SyncDir => return sync_dir(s),
        Op::WriteNamed(c) => {
            if let Some(f) = s.dir.named.and_then(|i| s.files.get_mut(i)) {
                *f = File { mem: Data::Whole(c.clone()), dur: Data::Torn };
            }
        }
    }
    s
}

/// A crash and the restart after it: every file holds what was on disk, the folder is the one on
/// disk, and a temporary file that was in it is now a leftover.
pub fn crash<C: Clone>(s: &Disk<C>) -> Disk<C> {
    let mut left = s.disk.left.clone();
    left.extend(s.disk.temp);
    let dir = Dir { named: s.disk.named, temp: None, left };
    Disk {
        files: s.files.iter().map(|f| File { mem: f.dur.clone(), dur: f.dur.clone() }).collect(),
        dir: dir.clone(),
        disk: dir,
    }
}

/// Remove the leftovers.
pub fn sweep<C>(mut s: Disk<C>) -> Disk<C> {
    s.dir.left.clear();
    s.disk.left.clear();
    s
}

/// What a program reads at the name.
pub fn read<C: Clone>(s: &Disk<C>) -> Option<Data<C>> {
    s.dir.named.and_then(|i| s.files.get(i)).map(|f| f.mem.clone())
}

/// Every state a crash may find while a program runs `ops` from `s`: before any step, with the
/// system writing the folder on its own between steps or not. With `done`, only the states the
/// program may have left when it has run every step and returned.
pub fn moments<C: Clone>(s: Disk<C>, ops: &[Op<C>], done: bool) -> Vec<Disk<C>> {
    let mut out = Vec::new();
    for now in [s.clone(), sync_dir(s)] {
        match ops.split_first() {
            None => out.push(now),
            Some((op, rest)) => {
                if !done {
                    out.push(now.clone());
                }
                out.extend(moments(step(now, op), rest, done));
            }
        }
    }
    out
}

/// A folder made a moment ago (8 Dec 2026): the disk inside it, and whether the folder above it
/// holds its name on disk.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct NewFolder<C> {
    pub inner: Disk<C>,
    pub linked: bool,
}

/// Sync the folder above: the disk now holds the name of the new folder. The system may also do
/// this on its own at any moment.
pub fn sync_above<C>(mut n: NewFolder<C>) -> NewFolder<C> {
    n.linked = true;
    n
}

/// A crash and the restart after it. When the disk does not hold the name of the new folder, the
/// folder is gone with all that was in it.
pub fn crash_new<C: Clone>(n: &NewFolder<C>) -> Option<Disk<C>> {
    if n.linked {
        Some(crash(&n.inner))
    } else {
        None
    }
}

/// What a program reads at the name inside the new folder after the restart: nothing when the
/// folder is gone.
pub fn read_new<C: Clone>(o: &Option<Disk<C>>) -> Option<Data<C>> {
    o.as_ref().and_then(read)
}

#[cfg(test)]
mod tests {
    use super::*;

    const A: u8 = 1;
    const B: u8 = 2;

    fn after_crash(ops: &[Op<u8>], done: bool) -> Vec<Option<Data<u8>>> {
        moments(clean(A), ops, done).iter().map(|t| read(&crash(t))).collect()
    }

    #[test]
    fn a_crash_at_any_moment_of_a_save_leaves_the_old_content_or_the_new() {
        let found = after_crash(&save(B), false);
        assert_eq!(found.len(), 62); // 5 crash points, the folder written by the system or not in each gap
        assert!(found.iter().all(|r| *r == Some(Data::Whole(A)) || *r == Some(Data::Whole(B)))); // storage_crash_old_or_new
        assert!(found.contains(&Some(Data::Whole(A))) && found.contains(&Some(Data::Whole(B))));
        // storage_crash_settled: the restart is a disk on which the next save starts as the first did
        for t in moments(clean(A), &save(B), false) {
            let r = crash(&t);
            let i = r.dir.named.unwrap();
            assert!(r.dir == r.disk && r.dir.temp.is_none() && r.files[i].mem == r.files[i].dur);
            let next = after_crash_from(r, &save(3));
            assert!(next.iter().all(|x| matches!(x, Some(Data::Whole(_)))));
        }
    }

    fn after_crash_from(s: Disk<u8>, ops: &[Op<u8>]) -> Vec<Option<Data<u8>>> {
        moments(s, ops, false).iter().map(|t| read(&crash(t))).collect()
    }

    #[test]
    fn a_save_that_has_returned_survives_a_crash() {
        for t in moments(clean(A), &save(B), true) {
            assert_eq!(read(&t), Some(Data::Whole(B))); // storage_saved_holds
            assert_eq!(read(&crash(&t)), Some(Data::Whole(B))); // storage_saved_survives
            assert_eq!(crash(&crash(&t)), crash(&t)); // storage_crash_keeps
        }
    }

    #[test]
    fn each_step_is_needed() {
        let torn = Some(Data::Torn);
        let (old, new) = (Some(Data::Whole(A)), Some(Data::Whole(B)));
        // storage_needs_temp: written over the named file itself
        assert!(after_crash(&[Op::WriteNamed(B)], false).contains(&torn));
        // storage_needs_sync_temp: the save returns, and the file may hold anything
        assert!(after_crash(&[Op::Write(B), Op::Rename, Op::SyncDir], true).contains(&torn));
        // storage_needs_sync_before_rename: the system writes the folder between the two
        assert!(after_crash(&[Op::Write(B), Op::Rename, Op::SyncTemp, Op::SyncDir], false).contains(&torn));
        // storage_needs_rename: the old content stays
        assert!(after_crash(&[Op::Write(B), Op::SyncTemp, Op::SyncDir], true).iter().all(|r| *r == old));
        // storage_needs_sync_dir: a reader saw the new content, and the crash brings the old back
        let no_sync = [Op::Write(B), Op::SyncTemp, Op::Rename];
        assert!(moments(clean(A), &no_sync, true).iter().all(|t| read(t) == new));
        assert!(after_crash(&no_sync, true).contains(&old));
        // storage_needs_rename_before_sync_dir: the same loss
        assert!(after_crash(&[Op::Write(B), Op::SyncTemp, Op::SyncDir, Op::Rename], true).contains(&old));
        // storage_old_or_new_without_sync_dir: that step is not needed for "old or new"
        assert!(after_crash(&no_sync, false).iter().all(|r| *r == old || *r == new));
    }

    #[test]
    fn a_save_whose_folder_sync_failed_is_in_place_and_not_known_to_survive() {
        let (old, new) = (Some(Data::Whole(A)), Some(Data::Whole(B)));
        let unsynced = [Op::Write(B), Op::SyncTemp, Op::Rename];
        let left = moments(clean(A), &unsynced, true);
        assert_eq!(left.len(), 16); // the folder written by the system or not, before each step and after the last
        for t in &left {
            // storage_failed_sync_dir_in_place: a reader sees the new content; a crash leaves old or new
            assert_eq!(read(t), new);
            let after = read(&crash(t));
            assert!(after == old || after == new);
            // storage_later_sync_dir_completes: a later sync of the folder that succeeds completes the save
            let u = sync_dir(t.clone());
            assert!(read(&u) == new && read(&crash(&u)) == new && u.dir == u.disk && u.dir.temp.is_none());
        }
        assert!(left.iter().any(|t| read(&crash(t)) == old) && left.iter().any(|t| read(&crash(t)) == new));
    }

    #[test]
    fn what_a_reader_sees_is_on_disk_once_it_has_synced_the_folder() {
        let new = Some(Data::Whole(B));
        // storage_seen_then_sync_dir_kept: at any moment of a save, when the file at the name is
        // whole on disk, a sync of the folder puts on disk what a reader sees there
        let mut seen = 0;
        for t in moments(clean(A), &save(B), false) {
            let f = &t.files[t.dir.named.unwrap()];
            if f.mem == f.dur {
                seen += 1;
                assert_eq!(read(&crash(&sync_dir(t.clone()))), read(&t));
            }
        }
        assert_eq!(seen, 62);
        // storage_drop_after_sync_dir_survives: after a save whose folder sync failed, a reader
        // that syncs the folder before it drops its copy loses nothing; without that sync the old
        // content can come back
        let left = moments(clean(A), &[Op::Write(B), Op::SyncTemp, Op::Rename], true);
        assert!(left.iter().all(|t| read(t) == new && read(&crash(&sync_dir(t.clone()))) == new));
        assert!(left.iter().any(|t| read(&crash(t)) == Some(Data::Whole(A))));
    }

    #[test]
    fn a_save_into_a_new_folder_needs_the_folder_above_synced() {
        for t in moments(clean(A), &save(B), true) {
            let made = NewFolder { inner: t, linked: false };
            // storage_new_folder_needs_sync_above: the save returned, and a crash leaves nothing at all
            assert_eq!(read(&made.inner), Some(Data::Whole(B)));
            assert_eq!(read_new(&crash_new(&made)), None);
            // storage_new_folder_synced_above, storage_new_folder_saved_survives
            let synced = sync_above(made.clone());
            assert_eq!(crash_new(&synced), Some(crash(&made.inner)));
            assert_eq!(read_new(&crash_new(&synced)), Some(Data::Whole(B)));
        }
    }

    #[test]
    fn a_leftover_temporary_file_changes_nothing_at_the_name() {
        let mut seen_leftover = false;
        for t in moments(clean(A), &save(B), false) {
            let r = crash(&t);
            seen_leftover |= r.dir.left == vec![1]; // storage_crash_can_leave_temp
            assert_eq!(read(&sweep(r.clone())), read(&r)); // storage_leftover_inert
            // storage_step_leaves_others: the next save does not touch the leftover
            for &k in &r.dir.left {
                for u in moments(r.clone(), &save(3), false) {
                    assert_eq!(u.files[k], r.files[k]);
                }
            }
        }
        assert!(seen_leftover);
    }
}
