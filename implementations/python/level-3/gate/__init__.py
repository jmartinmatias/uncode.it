"""
gate — Level 3 Primitive

An action runs only when its rule allows it. A rule may demand an approval from someone other
than the requester. Every request, approval, denial and completion is a level 2 record
(specs/level-3/gate/SPEC.md; proofs in proofs/lean/Uncode/Level3.lean).
"""

import importlib.util
import os
import re
from typing import Any, Dict, Optional, Tuple

__all__ = ["request", "approve", "deny", "start", "done", "fail", "status", "audit", "approval_message", "approvals", "requests", "checked", "check_message", "request_message", "rule_stamp", "stamp_for",
           "carried", "carry_state"]

_spec = importlib.util.spec_from_file_location(
    "uncode_level2_record",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "level-2", "record", "__init__.py"))
_record = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_record)
_chain = _record._chain
_sspec = importlib.util.spec_from_file_location(
    "uncode_level1_signature",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "level-1", "signature", "__init__.py"))
_signature = importlib.util.module_from_spec(_sspec)
_sspec.loader.exec_module(_signature)

# rule id -> {"approval": bool, "approvers": [who, ...], "needs": n, "keys": {who: public key}}
# needs: how many different people must approve (1 when not given).
# check: true when someone other than the requester must record a passing check first;
# checkers: who may (empty: anyone else). With keys, a check is signed like an approval.
# approvers empty: anyone other than the requester. keys given: every approval or denial must be
# signed by an approver whose public key is listed.
# askers: {who: public key} (13 Dec 2026). Given: only the people listed may ask under the rule, and
# every request is signed by its asker for its place in the log, the seal of the record before
# it. Whoever holds the asker's key may then not approve, deny or check that request under any
# name the rule lists a key for.
# stamped: true (24 Dec 2026). Given: every request under the rule carries the stamp of the rule,
# and is refused when that is not the stamp of the rule it is judged by. A request that carries a
# stamp is held to it under any rule.
# log: a text (25 Dec 2026), the name of the one log the rule is for; only with stamped: true. It is
# part of the stamp, so a request asked in one log is refused under rules that name another. Rules
# that name two logs are refused together.
Rules = Dict[str, dict]


def approval_message(kind: str, request_id: str, who: str, when: str, until: Optional[str] = None) -> list:
    """What an approver signs: the decision, the request it answers, who they are, and when.
    until (27 Dec 2026): the last time an approval is good, for one that has an end; it is signed too."""
    return ["uncode-gate", kind, request_id, who, when] + ([] if until is None else [until])


def request_message(after: str, who: str, what: str, rule: str, when: str, data: Any, stamp: Optional[str] = None) -> list:
    """What an asker signs: the place in the log the request is asked at (the seal of the record
    before it), who they are, what they ask, under which rule, when, and the data of the request.
    A signature made for one place is good at no other, so a signed request copied to another place
    is refused. The first place of every log is the same (64 zeros): what tells two logs apart is
    `log` in the rule.
    stamp: the stamp of the rule, for a request that carries one; the asker then signs it too."""
    return ["uncode-gate", "request", after, who, what, rule, when, data] + ([] if stamp is None else [stamp])


def _log_name(rule: Any) -> Optional[str]:
    """The log a rule names, or None. Only a text that is not empty is a name, and not one that holds a
    surrogate or U+FFFD: the hash reads what is not valid text as U+FFFD, and Go's JSON reader does so
    before Go sees it, so two such names could have one stamp."""
    name = rule.get("log") if isinstance(rule, dict) else None
    return name if isinstance(name, str) and name and not re.search("[\ud800-\udfff\ufffd]", name) else None


def rule_stamp(rule: dict) -> str:
    """The stamp of a rule: the level 0 hash of what the gate reads of it, each part in one form
    (a list as it is written, a table by its names, `needs` as the count it means)."""
    listed = lambda name: list(rule.get(name)) if isinstance(rule.get(name), (list, tuple)) else []
    table = lambda name: dict(rule.get(name)) if isinstance(rule.get(name), dict) else {}
    parts = {
        "approval": rule.get("approval") is True, "approvers": listed("approvers"), "askers": table("askers"),
        "check": rule.get("check") is True, "checkers": listed("checkers"), "keys": table("keys"),
        "needs": _count({"r": rule}, "r"), "stamped": rule.get("stamped") is True}
    if _log_name(rule) is not None:
        parts["log"] = _log_name(rule)  # left out when the rule names none: the stamp is then what it was
    return _signature._hash.hash_value(["uncode-gate", "rule", parts])


def stamp_for(rules: Rules, rule: str) -> Optional[str]:
    """The stamp a request under this rule must carry, or None when the rule asks for none."""
    r = rules.get(rule) if isinstance(rules, dict) else None
    return rule_stamp(r) if isinstance(r, dict) and r.get("stamped") is True and _well_formed(r) else None


def _askers(rules: Rules, rule: str) -> dict:
    # A table that is not one counts as empty here: a request under such a rule is refused when it
    # is asked, but one carried over from an older file is met again without that check.
    askers = rules.get(rule, {}).get("askers")
    return askers if isinstance(askers, dict) else {}


def _own_key(rules: Rules, rule: str, who: str, asker: Optional[str]) -> bool:
    """Whether `who`, deciding on a request, holds the key its asker asked with."""
    mine, theirs = (rules[rule].get("keys") or {}).get(who), _askers(rules, rule).get(asker)
    return mine is not None and mine == theirs


def _key_used(rules: Rules, rule: str, who: str, approved: list) -> bool:
    """Whether the key listed for `who` is the key of someone who has approved already: two names
    with one key are one party, and count once (25 Dec 2026)."""
    keys = rules[rule].get("keys") or {}
    return keys.get(who) is not None and any(keys.get(a) == keys[who] for a in approved)


def _needs(rules: Rules, rule: str) -> bool:
    return rules.get(rule, {}).get("approval", False) is True


def _checks(rules: Rules, rule: str) -> bool:
    return rules.get(rule, {}).get("check", False) is True


def check_message(request_id: str, who: str, when: str, passed: bool, evidence: Any) -> list:
    """What a checker signs: the request, who they are, when, whether it passed, and what they saw."""
    return ["uncode-gate", "check", request_id, who, when, passed, evidence]


# What a record that answers a request says it is, by the kind in its detail.
_WORDS = {"approval": "approve", "denial": "deny", "check": "check", "start": "start", "done": "done", "failure": "fail"}
MAX_COUNT = 2 ** 53 - 1  # the largest whole number every language reads back as it was written


def _whole(n: Any) -> bool:
    return not isinstance(n, bool) and isinstance(n, (int, float)) and n == n and n not in (float("inf"), float("-inf")) and n == int(n)


def _count(rules: Rules, rule: str) -> int:
    n = rules.get(rule, {}).get("needs", 1)
    return int(n) if _whole(n) and n > 1 else 1


_RULE_NAMES = ("approval", "approvers", "needs", "keys", "check", "checkers", "askers", "stamped", "log")


def _well_formed(rule: Any) -> bool:
    """A rule whose `approval` and `check`, when given, are true or false. Until 6 Dec 2026 anything
    else was read as "no": `approval: 1`, `"true"` or `"yes"` meant no approval was needed. Such a
    rule is now refused, not guessed at. (`needs` keeps its rule: anything that is not a whole
    number above one means one; 2.0, which a JSON reader may give for 2, is 2, as in TypeScript.)"""
    if not isinstance(rule, dict):
        return False
    # (25 Dec 2026) A rule that says who approves, or how many, and leaves out whether an approval is
    # wanted was read as "no approval": one forgotten or misspelled word and the action ran at once.
    # The same for who checks. Such a rule contradicts itself and is refused.
    for flag, names in (("approval", ("approvers", "needs")), ("check", ("checkers",))):
        if flag not in rule and any(rule.get(name) is not None for name in names):
            return False
    askers = rule.get("askers")
    if askers is not None and not (isinstance(askers, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in askers.items())):
        return False
    if rule.get("log") is not None and (_log_name(rule) is None or rule.get("stamped") is not True):
        return False  # a name no stamp covers would promise what it does not give
    # (25 Dec 2026) Every rule is read as strictly as a stamped one: its lists are lists of texts and
    # its keys a table of texts. Until then `approvers: "person:ana"`, one text where a list belongs,
    # let anyone approve whose name is a part of it ("person", "ana"), and `keys: []` asked for no
    # signature. Go's rules are typed and refused both. A name that is one of the gate's in other
    # letters ("Approval") is refused too: it was a remark here and a field to Go.
    # A set of names, which JSON cannot hold, is a list to a rule without a stamp, as before.
    texts = lambda xs: all(isinstance(x, str) for x in xs)
    lists = (list, tuple) if rule.get("stamped") is True else (list, tuple, set, frozenset)
    for name in ("approvers", "checkers"):
        if rule.get(name) is not None and not (isinstance(rule[name], lists) and texts(rule[name])):
            return False
    keys = rule.get("keys")
    if keys is not None and not (isinstance(keys, dict) and texts(keys) and texts(keys.values())):
        return False
    if any(isinstance(name, str) and name not in _RULE_NAMES and name.lower() in _RULE_NAMES for name in rule):
        return False
    # (24 Dec 2026) A count above the largest whole number every language reads back as written
    # is refused: Python kept 2**53 + 1 as it was and TypeScript read 2**53, so the two gave
    # different stamps for the same rule.
    if _whole(rule.get("needs")) and rule["needs"] > MAX_COUNT:
        return False
    return all(isinstance(rule[flag], bool) for flag in ("approval", "check", "stamped") if flag in rule)


def _lapse(rules: Rules, q: list, when: str) -> None:
    """Take out the approvals whose end is before `when` (27 Dec 2026). An allowed request that then
    has too few waits again, and whoever approved it may approve it again. What has started stays."""
    if q[2] in ("waiting", "allowed") and any(end is not None and end < when for end in q[5]):
        good = [(who, end) for who, end in zip(q[3], q[5]) if end is None or end >= when]
        q[3], q[5] = [who for who, _ in good], [end for _, end in good]
        if len(q[3]) < _count(rules, q[1]):
            q[2] = "waiting"


def _step(rules: Rules, state: dict, r: dict, seal: str, after: str) -> str:
    """Apply one record to the state. Returns the reason it is refused, or "" when accepted.
    `after` is the seal of the record before this one: the place a signed request is signed for."""
    d = r["detail"]
    kind = d.get("kind") if isinstance(d, dict) else None
    if kind == "request":
        if r["rule"] not in rules:
            return "unknown rule"
        if not _well_formed(rules[r["rule"]]):
            return "rule is not well formed"
        listed = rules[r["rule"]].get("approvers") or []
        if _needs(rules, r["rule"]) and listed and _count(rules, r["rule"]) > len(set(listed) - {r["who"]}):
            return "rule asks for more approvers than it lists"
        name = _log_name(rules[r["rule"]])
        if name is not None and any(_log_name(other) not in (None, name) for other in rules.values()):
            return "rules name more than one log"
        stamp = d.get("stamp")
        if stamp is None and rules[r["rule"]].get("stamped") is True:
            return "no rule stamp"
        if stamp is not None and stamp != rule_stamp(rules[r["rule"]]):
            return "rule does not match its stamp"
        askers = _askers(rules, r["rule"])
        if askers:
            if r["who"] not in askers:
                return "no key for asker"
            if not _signature.verify(request_message(after, r["who"], r["what"], r["rule"], r["when"], d.get("data"), stamp), d.get("sig"), askers[r["who"]]):
                return "bad signature"
        held = _needs(rules, r["rule"]) or _checks(rules, r["rule"])
        state[seal] = [r["who"], r["rule"], "waiting" if held else "allowed", [], None, []]
        return ""
    if kind not in ("approval", "denial", "check", "start", "done", "failure"):
        return "not a gate record"
    q = state.get(d.get("ref")) if isinstance(d.get("ref"), str) else None
    if q is None:
        return "no such request"
    # (25 Dec 2026) The record's own words say what its detail says: a signed approval could be
    # sealed again as a record that reads "deny" under another rule, and the audit passed it.
    if (r["what"], r["rule"]) != (_WORDS[kind], q[1]):
        return "not a gate record"
    _lapse(rules, q, r["when"])
    if kind in ("start", "done", "failure"):
        ready = {"start": ("allowed",), "done": ("allowed", "started"), "failure": ("started",)}[kind]
        if q[2] not in ready:
            return "not started" if kind == "failure" else "not allowed"
        if r["who"] != q[0]:
            return "wrong actor"
        q[2] = {"start": "started", "done": "done", "failure": "failed"}[kind]
        return ""
    if kind == "check":
        if not _checks(rules, q[1]):
            return "no check needed"
        if q[2] != "waiting":
            return "already decided"
        if r["who"] == q[0] or _own_key(rules, q[1], r["who"], q[0]):
            return "self check"
        checkers = rules[q[1]].get("checkers") or []
        if checkers and r["who"] not in checkers:
            return "not a checker"
        if not isinstance(d.get("passed"), bool):
            return "not a gate record"
        keys = rules[q[1]].get("keys") or {}
        if keys:
            if r["who"] not in keys:
                return "no key for checker"
            if not _signature.verify(check_message(d["ref"], r["who"], r["when"], d["passed"], d.get("evidence")), d.get("sig"), keys[r["who"]]):
                return "bad signature"
        q[4] = d["passed"]
        if d["passed"] and not _needs(rules, q[1]):
            q[2] = "allowed"
        return ""
    if not _needs(rules, q[1]):
        return "no approval needed"
    if q[2] != "waiting" and not (kind == "denial" and q[2] == "allowed"):  # a no counts until the action starts (27 Dec 2026)
        return "already decided"
    if r["who"] == q[0] or _own_key(rules, q[1], r["who"], q[0]):
        return "self approval"
    approvers = rules[q[1]].get("approvers") or []
    if approvers and r["who"] not in approvers:
        return "not an approver"
    until = d.get("until") if kind == "approval" else None
    if until is not None and not _record.is_when(until):
        return "not a gate record"
    keys = rules[q[1]].get("keys") or {}
    if keys:
        if r["who"] not in keys:
            return "no key for approver"
        if not _signature.verify(approval_message(kind, d["ref"], r["who"], r["when"], until), d.get("sig"), keys[r["who"]]):
            return "bad signature"
    if kind == "denial":
        q[2] = "denied"
        return ""
    if _checks(rules, q[1]) and q[4] is not True:
        return "not checked"
    if r["who"] in q[3]:
        return "already approved by this person"
    if _key_used(rules, q[1], r["who"], q[3]):
        return "already approved with this key"
    q[3].append(r["who"])
    q[5].append(until)
    if len(q[3]) >= _count(rules, q[1]):
        q[2] = "allowed"
    return ""


# ---- a log in several files (7 Dec 2026; specs/level-4/keeper/SPEC.md, "A log in several files") ----
# A keeper may go on in a new file once its log is long. The first record of the new file is then
# a carry record: what the gate had read from all the files before it. The gate takes its state
# from that record and replays the rest of the file as before. A carry record anywhere else in a
# log is refused like any record that is not the gate's.
_HEX64 = re.compile(r"[0-9a-f]{64}")
_OPEN = ("waiting", "allowed", "started")
_ENDED = ("denied", "done", "failed")
_ROW = ("approvals", "checked", "data", "id", "rule", "status", "what", "when", "who")
_BAD_CARRY = "carry record is not well formed"
# (26 Dec 2026) What a carry record of the third form says of a request that ended in the file before:
# id, who, rule and how, and where it has them the key, the machine and the slip it was asked with.
_ENDED_ROW = {"id", "who", "rule", "how"}
_ENDED_MORE = {"key", "machine", "slip"}


def _is_id(x: Any) -> bool:
    return isinstance(x, str) and _HEX64.fullmatch(x) is not None


def carried(log) -> Optional[dict]:
    """The detail of the carry record a log starts with, or None when it starts with none."""
    if len(log) == 0 or not isinstance(log[0], dict):
        return None
    entry = log[0].get("entry")
    detail = entry.get("detail") if isinstance(entry, dict) else None
    return detail if isinstance(detail, dict) and detail.get("kind") == "carry" else None


def names_all(carry: dict) -> bool:
    """Whether this carry record is of the second form, which names every finished request of all the
    files before it. One of the third form (26 Dec 2026) names those that ended in the file before."""
    return "finished" in carry


def ended_ok(ended: Any) -> bool:
    """Whether `ended`, of a carry record of the third form, is well formed."""
    if not isinstance(ended, list):
        return False
    for row in ended:
        if not isinstance(row, dict) or not _ENDED_ROW <= row.keys() or not all(isinstance(v, str) for v in row.values()):
            return False
        if len(row) > 4 and not row.keys() <= _ENDED_ROW | _ENDED_MORE:
            return False
        if not _is_id(row["id"]) or not row["who"] or not row["rule"] or row["how"] not in _ENDED or ("slip" in row and not _is_id(row["slip"])):
            return False
    return True


def _seed(state: dict, r: dict, rules: Rules, known: bool = False) -> str:
    """Take the state from a carry record. Returns the reason it is refused, or "".
    `open` holds every request that is waiting, allowed or started, in full, oldest first.
    `ended` holds those that ended in the file before, in the order `requests` gives them; of a
    finished request the gate reads only its rule and that it is finished. The second form has
    `finished` in its place: by rule and by how it ended, the ids of all of them in text order.
    known: the caller has checked this record, so its finished requests are not looked at one by one."""
    d = r["detail"]
    all_of_them = names_all(d)
    rows, ended = d.get("open"), d["finished"] if all_of_them else d.get("ended")
    if (r["who"], r["what"], r["rule"]) != ("keeper", "carry", "carry") or not isinstance(rows, list) \
            or not (isinstance(ended, dict) and "ended" not in d if all_of_them else known or ended_ok(ended)):
        return _BAD_CARRY
    for row in rows:
        if not isinstance(row, dict) or tuple(sorted(k for k in row if k not in ("stamp", "until"))) != _ROW or not _is_id(row["id"]) or row["id"] in state:
            return _BAD_CARRY
        if not all(isinstance(row[key], str) and row[key] for key in ("who", "what", "rule")) or not _record.is_when(row["when"]):
            return _BAD_CARRY
        names = row["approvals"]
        if row["status"] not in _OPEN or not isinstance(names, list) or not all(isinstance(a, str) and a for a in names) \
                or len(set(names)) != len(names) or not (row["checked"] is None or isinstance(row["checked"], bool)):
            return _BAD_CARRY
        ends = row.get("until", [None] * len(names))  # the end of each approval, or None, in the order of `approvals` (27 Dec 2026)
        if not isinstance(ends, list) or len(ends) != len(names) or "until" in row and not any(ends) or not all(end is None or _record.is_when(end) for end in ends):
            return _BAD_CARRY
        # An open request keeps the stamp of its rule across a roll-over (24 Dec 2026), and is
        # held to it as on the day it was asked: the carried request is judged by the same rule.
        rule = rules.get(row["rule"])
        if "stamp" in row:
            if row["stamp"] is None:
                return _BAD_CARRY
            if not _well_formed(rule) or row["stamp"] != rule_stamp(rule):
                return "rule does not match its stamp"
        # (25 Dec 2026) Its rule is asked the same as on that day, too: in a single file the request
        # itself is refused under a rule that cannot be read, and here only its approval came by.
        # (27 Dec 2026) And one whose rule is no longer there is refused as there, or what was
        # approved under a rule could still start after the rule was taken away.
        elif row["rule"] not in rules:
            return "unknown rule"
        elif not _well_formed(rule):
            return "rule is not well formed"
        elif rule is not None and rule.get("stamped") is True:
            return "no rule stamp"
        state[row["id"]] = [row["who"], row["rule"], row["status"], list(names), row["checked"], list(ends)]
    if not all_of_them:
        for row in ended:
            if row["id"] in state:
                return _BAD_CARRY
            state[row["id"]] = [None, row["rule"], row["how"], [], None, []]
        return ""
    for rule, by in ended.items():
        if not rule or not isinstance(by, dict) or not by:
            return _BAD_CARRY
        for how, ids in by.items():
            if known:
                state.update(dict.fromkeys(ids, [None, rule, how, [], None, []]))  # one row for all: nothing changes a finished request
                continue
            if how not in _ENDED or not isinstance(ids, list) or not ids:
                return _BAD_CARRY
            last = ""
            for rid in ids:
                if not _is_id(rid) or rid <= last or rid in state:
                    return _BAD_CARRY
                state[rid], last = [None, rule, how, [], None, []], rid
    return ""


def carry_state(rules: Rules, log, rows: Optional[list] = None) -> dict:
    """What a carry record of the second form, written after this log, holds of the gate's state:
    {open, finished}. No keeper writes that form since 26 Dec 2026; the logs that have it are checked.
    It is a function of the rules and the log alone, so whoever checks a log in several files
    computes it again from the file before and compares. The log may itself start with a carry, of
    this form: one of the third form does not name every finished request, and is refused here.
    rows: what `requests` gives for this very log, from a caller that has it: the log is then not checked again."""
    if rows is None:
        rows = requests(rules, log)
    before = carried(log)
    if before is not None and not names_all(before):
        raise ValueError("gate: the carry record this log starts with does not name every finished request")
    ended = {rule: {how: list(ids) for how, ids in by.items()} for rule, by in before["finished"].items()} if before else {}
    for row in rows:
        if row["status"] in _ENDED:
            ended.setdefault(row["rule"], {}).setdefault(row["status"], []).append(row["id"])
    for by in ended.values():
        for ids in by.values():
            ids.sort()
    return {"open": [row for row in rows if row["status"] in _OPEN], "finished": ended}


def _replay(rules: Rules, log, known: int = 0) -> Tuple[dict, int, str]:
    state: dict = {}
    for at, link in enumerate(log):
        if at == 0 and carried(log) is not None:
            reason = _seed(state, link["entry"], rules, known > 0)
            if reason:
                return state, 0, reason
            continue
        reason = _step(rules, state, link["entry"], link["seal"], link["prev"])
        if reason:
            return state, at, reason
    return state, len(log), ""


def _judge(rules: Rules, log, known: int = 0) -> Tuple[dict, dict]:
    """The log checked and replayed, once: the state, and what audit says."""
    c = _record.check(log, known)
    if not c["ok"]:
        return {}, c
    state, at, reason = _replay(rules, log, known)
    return state, {"ok": False, "at": at, "reason": reason} if reason else {"ok": True, "at": -1, "reason": ""}


def audit(rules: Rules, log) -> dict:
    """Replay the whole log against the rules: {ok, at, reason} for the first entry that should not be there."""
    return _judge(rules, log)[1]


def _state(rules: Rules, log, known: int = 0) -> dict:
    state, verdict = _judge(rules, log, known)
    if not verdict["ok"]:
        raise ValueError("gate: the log does not check out")
    return state


def _put(rules: Rules, log, state: dict, r: dict):
    """Add one record, if the rules let it. state: that of this same log."""
    reason = _step(rules, state, r, "", _chain.head(log))
    if reason:
        raise ValueError("gate: " + reason)
    return _record.add(log, r)


def request(rules: Rules, log, who: str, what: str, rule: str, when: str, data: Any = None, sig: Optional[str] = None):
    """Ask to do something under a rule. The id of the request is the head of the log returned.
    sig: the asker's signature of request_message(head of the log, who, what, rule, when, data),
    when the rule lists askers; under a stamped rule, of that message with stamp_for(rules, rule).
    Under a stamped rule the request carries the stamp of the rule; the gate puts it there."""
    detail = {"kind": "request", "data": data}
    stamp = stamp_for(rules, rule)
    if stamp is not None:
        detail["stamp"] = stamp
    if sig is not None:
        detail["sig"] = sig
    r = _record.make(who, what, rule, when, detail)
    return _put(rules, log, _state(rules, log), r)


def _find(rules: Rules, log, request_id: str) -> Tuple[dict, list]:
    """The state of the log, and the request with this id in it."""
    state = _state(rules, log)
    if state.get(request_id) is None:
        raise ValueError("gate: no such request")
    return state, state[request_id]


def _answer(rules: Rules, log, who: str, request_id: str, when: str, what: str, detail: dict, sig: Optional[str]):
    state, q = _find(rules, log, request_id)
    if sig is not None:
        detail["sig"] = sig
    return _put(rules, log, state, _record.make(who, what, q[1], when, detail))


def checked(rules: Rules, log, who: str, request_id: str, when: str, passed: bool, evidence: Any = None, sig: Optional[str] = None):
    """Record that who ran the request's check and whether it passed, with what they saw.
    sig: the checker's signature of check_message(...), when the rule lists keys."""
    return _answer(rules, log, who, request_id, when, "check", {"kind": "check", "ref": request_id, "passed": passed, "evidence": evidence}, sig)


def approve(rules: Rules, log, who: str, request_id: str, when: str, sig: Optional[str] = None, until: Optional[str] = None):
    """sig: the approver's signature of approval_message("approval", request_id, who, when, until), when the rule lists keys.
    until: the last time at which the approval is good. After it the request waits again; without it the approval has no end."""
    detail = {"kind": "approval", "ref": request_id}
    if until is not None:
        detail["until"] = until
    return _answer(rules, log, who, request_id, when, "approve", detail, sig)


def deny(rules: Rules, log, who: str, request_id: str, when: str, sig: Optional[str] = None):
    """A no. Final, and good until the action starts: it also takes back a yes (27 Dec 2026)."""
    return _answer(rules, log, who, request_id, when, "deny", {"kind": "denial", "ref": request_id}, sig)


_NO_RESULT = object()


def _own(rules: Rules, log, request_id: str, when: str, what: str, detail: dict):
    state, q = _find(rules, log, request_id)
    if q[0] is None:
        # A request that finished in an older file: the gate takes from the carry record its rule and
        # how it ended, not who asked. It is refused as it would be with the whole history in one file.
        raise ValueError("gate: " + ("not started" if detail["kind"] == "failure" else "not allowed"))
    return _put(rules, log, state, _record.make(q[0], what, q[1], when, detail))


def start(rules: Rules, log, request_id: str, when: str):
    """Record that the requester is about to act on the outside world. Refused unless the request
    is allowed, and refused a second time: an action starts at most once."""
    return _own(rules, log, request_id, when, "start", {"kind": "start", "ref": request_id})


def done(rules: Rules, log, request_id: str, when: str, result: Any = _NO_RESULT):
    """Record that the requester carried the action out, with what came back if given.
    Refused unless the request is allowed or started."""
    detail = {"kind": "done", "ref": request_id}
    if result is not _NO_RESULT:
        detail["result"] = result
    return _own(rules, log, request_id, when, "done", detail)


def fail(rules: Rules, log, request_id: str, when: str, reason: str):
    """Record that a started action did not complete, or that its outcome is unknown. Final."""
    return _own(rules, log, request_id, when, "fail", {"kind": "failure", "ref": request_id, "reason": reason})


def status(rules: Rules, log, request_id: str) -> str:
    """allowed, waiting, denied, started, done, failed, or unknown."""
    q: Optional[list] = _state(rules, log).get(request_id)
    return q[2] if q else "unknown"


def approvals(rules: Rules, log, request_id: str) -> list:
    """Who has approved the request so far, in order."""
    q = _state(rules, log).get(request_id)
    return list(q[3]) if q else []


def requests(rules: Rules, log, known: int = 0, at: Optional[str] = None) -> list:
    """Every request in the log, oldest first, with where it stands and who has approved it.
    A log that starts with a carry record gives the open requests it carries first; the requests
    that finished in older files are not in it (the keeper's `requests` reads those files).
    A request that carries the stamp of its rule has it here too, as `stamp`, and one with approvals
    that have an end has those as `until`, a list in the order of `approvals`, None for one without an end.
    at: a time. Given: where each stands then, so an approval whose end is before it no longer counts.
    Without it: where each stood at the last record about it.
    known: 1 when the log starts with a carry record the caller has worked out itself, from the file
    before it: that record is then taken as it is. Every other record is checked, as always."""
    state = _state(rules, log, known)
    out = []

    def tell(rid, asked, data, stamp):
        q = state[rid]
        if at is not None:
            _lapse(rules, q, at)
        out.append({"id": rid, **{name: asked[name] for name in ("who", "what", "rule", "when")},
                    "data": data, "status": q[2], "approvals": list(q[3]), "checked": q[4]})
        if stamp is not None:
            out[-1]["stamp"] = stamp
        if any(q[5]):
            out[-1]["until"] = list(q[5])

    before = carried(log)
    for row in (before["open"] if before else []):
        tell(row["id"], row, row["data"], row.get("stamp"))
    for link in log:
        e = link["entry"]
        if isinstance(e["detail"], dict) and e["detail"].get("kind") == "request":
            tell(link["seal"], e, e["detail"].get("data"), e["detail"].get("stamp"))
    return out
