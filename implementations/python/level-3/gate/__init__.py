"""
gate — Level 3 Primitive

An action runs only when its rule allows it. A rule may demand an approval from someone other
than the requester. Every request, approval, denial and completion is a level 2 record
(specs/level-3/gate/SPEC.md; proofs in proofs/lean/Uncode/Level3.lean).
"""

import importlib.util
import os
from typing import Any, Dict, Optional, Tuple

__all__ = ["request", "approve", "deny", "start", "done", "fail", "status", "audit", "approval_message", "approvals", "requests", "checked", "check_message"]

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
Rules = Dict[str, dict]


def approval_message(kind: str, request_id: str, who: str, when: str) -> list:
    """What an approver signs: the decision, the request it answers, who they are, and when."""
    return ["uncode-gate", kind, request_id, who, when]


def _needs(rules: Rules, rule: str) -> bool:
    return rules.get(rule, {}).get("approval", False) is True


def _checks(rules: Rules, rule: str) -> bool:
    return rules.get(rule, {}).get("check", False) is True


def check_message(request_id: str, who: str, when: str, passed: bool, evidence: Any) -> list:
    """What a checker signs: the request, who they are, when, whether it passed, and what they saw."""
    return ["uncode-gate", "check", request_id, who, when, passed, evidence]


def _whole(n: Any) -> bool:
    return not isinstance(n, bool) and isinstance(n, (int, float)) and n == n and n not in (float("inf"), float("-inf")) and n == int(n)


def _count(rules: Rules, rule: str) -> int:
    n = rules.get(rule, {}).get("needs", 1)
    return int(n) if _whole(n) and n > 1 else 1


def _well_formed(rule: Any) -> bool:
    """A rule whose `approval` and `check`, when given, are true or false. Until 6 Dec 2026 anything
    else was read as "no": `approval: 1`, `"true"` or `"yes"` meant no approval was needed. Such a
    rule is now refused, not guessed at. (`needs` keeps its rule: anything that is not a whole
    number above one means one; 2.0, which a JSON reader may give for 2, is 2, as in TypeScript.)"""
    if not isinstance(rule, dict):
        return False
    return all(isinstance(rule[flag], bool) for flag in ("approval", "check") if flag in rule)


def _step(rules: Rules, state: dict, r: dict, seal: str) -> str:
    """Apply one record to the state. Returns the reason it is refused, or "" when accepted."""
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
        held = _needs(rules, r["rule"]) or _checks(rules, r["rule"])
        state[seal] = [r["who"], r["rule"], "waiting" if held else "allowed", [], None]
        return ""
    if kind not in ("approval", "denial", "check", "start", "done", "failure"):
        return "not a gate record"
    q = state.get(d.get("ref")) if isinstance(d.get("ref"), str) else None
    if q is None:
        return "no such request"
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
        if r["who"] == q[0]:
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
    if q[2] != "waiting":
        return "already decided"
    if r["who"] == q[0]:
        return "self approval"
    approvers = rules[q[1]].get("approvers") or []
    if approvers and r["who"] not in approvers:
        return "not an approver"
    keys = rules[q[1]].get("keys") or {}
    if keys:
        if r["who"] not in keys:
            return "no key for approver"
        if not _signature.verify(approval_message(kind, d["ref"], r["who"], r["when"]), d.get("sig"), keys[r["who"]]):
            return "bad signature"
    if kind == "denial":
        q[2] = "denied"
        return ""
    if _checks(rules, q[1]) and q[4] is not True:
        return "not checked"
    if r["who"] in q[3]:
        return "already approved by this person"
    q[3].append(r["who"])
    if len(q[3]) >= _count(rules, q[1]):
        q[2] = "allowed"
    return ""


def _replay(rules: Rules, log) -> Tuple[dict, int, str]:
    state: dict = {}
    for at, link in enumerate(log):
        reason = _step(rules, state, link["entry"], link["seal"])
        if reason:
            return state, at, reason
    return state, len(log), ""


def audit(rules: Rules, log) -> dict:
    """Replay the whole log against the rules: {ok, at, reason} for the first entry that should not be there."""
    c = _record.check(log)
    if not c["ok"]:
        return c
    _, at, reason = _replay(rules, log)
    return {"ok": False, "at": at, "reason": reason} if reason else {"ok": True, "at": -1, "reason": ""}


def _state(rules: Rules, log) -> dict:
    if not audit(rules, log)["ok"]:
        raise ValueError("gate: the log does not check out")
    return _replay(rules, log)[0]


def _put(rules: Rules, log, r: dict):
    reason = _step(rules, _state(rules, log), r, "")
    if reason:
        raise ValueError("gate: " + reason)
    return _record.add(log, r)


def request(rules: Rules, log, who: str, what: str, rule: str, when: str, data: Any = None):
    """Ask to do something under a rule. The id of the request is the head of the log returned."""
    return _put(rules, log, _record.make(who, what, rule, when, {"kind": "request", "data": data}))


def _answer(rules: Rules, log, who: str, request_id: str, when: str, kind: str, sig: Optional[str]):
    q = _state(rules, log).get(request_id)
    if q is None:
        raise ValueError("gate: no such request")
    what = "approve" if kind == "approval" else "deny"
    detail = {"kind": kind, "ref": request_id}
    if sig is not None:
        detail["sig"] = sig
    return _put(rules, log, _record.make(who, what, q[1], when, detail))


def checked(rules: Rules, log, who: str, request_id: str, when: str, passed: bool, evidence: Any = None, sig: Optional[str] = None):
    """Record that who ran the request's check and whether it passed, with what they saw.
    sig: the checker's signature of check_message(...), when the rule lists keys."""
    q = _state(rules, log).get(request_id)
    if q is None:
        raise ValueError("gate: no such request")
    detail = {"kind": "check", "ref": request_id, "passed": passed, "evidence": evidence}
    if sig is not None:
        detail["sig"] = sig
    return _put(rules, log, _record.make(who, "check", q[1], when, detail))


def approve(rules: Rules, log, who: str, request_id: str, when: str, sig: Optional[str] = None):
    """sig: the approver's signature of approval_message("approval", request_id, who, when), when the rule lists keys."""
    return _answer(rules, log, who, request_id, when, "approval", sig)


def deny(rules: Rules, log, who: str, request_id: str, when: str, sig: Optional[str] = None):
    return _answer(rules, log, who, request_id, when, "denial", sig)


_NO_RESULT = object()


def _own(rules: Rules, log, request_id: str, when: str, what: str, detail: dict):
    q = _state(rules, log).get(request_id)
    if q is None:
        raise ValueError("gate: no such request")
    return _put(rules, log, _record.make(q[0], what, q[1], when, detail))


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


def requests(rules: Rules, log) -> list:
    """Every request in the log, oldest first, with where it stands and who has approved it."""
    state = _state(rules, log)
    out = []
    for link in log:
        e = link["entry"]
        if isinstance(e["detail"], dict) and e["detail"].get("kind") == "request":
            q = state[link["seal"]]
            out.append({"id": link["seal"], "who": e["who"], "what": e["what"], "rule": e["rule"], "when": e["when"],
                        "data": e["detail"].get("data"), "status": q[2], "approvals": list(q[3]), "checked": q[4]})
    return out
