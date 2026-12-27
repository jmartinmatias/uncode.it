#!/usr/bin/env python3
"""The agent's side of the broker: this one file, with nothing to install and nothing to keep secret.
From a shell the same is `uncode ask` and `uncode mcp`; this is for an agent written in Python.

  from agent import Broker
  broker = Broker()                                            where the installer puts the socket
  broker.tools()                                               what there is, and whose yes it needs
  broker.call("pay", {"to": "acme", "euros": 80}, key="invoice-1042")    ask; it runs if the rules allow it now
  broker.story("invoice-1042")                                 how that call stands

  agent.py mcp [SOCKET]   the same for any agent that speaks the Model Context Protocol (over stdin and stdout)

The key is your own name for the step. The same key is the same call: ask again as often as you
like, after a crash too, and it is never done twice. A new key is a new call.
"""
import json
import socket
import sys

SOCKET = "/var/lib/uncode-socket/broker.sock"
COMMAND, START = "uncode", "restart"  # what a person types; uncode.py puts here what is true for this machine


class BrokerError(Exception):
    """The broker said no, and why."""


class Broker:
    def __init__(self, path=SOCKET):
        self.path = path

    def _ask(self, **message):
        with socket.socket(socket.AF_UNIX) as s:
            try:
                s.connect(self.path)
            except OSError as err:
                raise BrokerError(f"no broker answers at {self.path} ({err.strerror}), so nothing was asked. A person can start it: sudo {COMMAND} {START}") from None
            s.sendall(json.dumps(message, allow_nan=False).encode() + b"\n")
            raw = b""
            while not raw.endswith(b"\n"):
                more = s.recv(65536)
                if not more:
                    raise BrokerError("the broker went away before it answered: ask again with the same key")
                raw += more
        answer = json.loads(raw)
        if not answer["ok"]:
            raise BrokerError(answer["why"])
        return answer["is"]

    def tools(self):
        return self._ask(op="tools")

    def call(self, tool, args=None, key=None):
        return self._ask(op="call", tool=tool, args={} if args is None else args, key=key)

    def story(self, key):
        return self._ask(op="story", key=key)


def in_words(s):
    """A story, told so that a model knows what to do next."""
    key = json.dumps(s["key"])
    ended = str(s["reason"]).split(": ")[0]  # NotDone and Unsure are the words of ready.py
    again = {"NotDone": f"Nothing was done. When you have put right what was wrong, ask again under a new key: {key} is used up.",
             "Unsure": "It may have been done. Do not ask again under another key: a person has to look first."}.get(
        ended, f"The key {key} is used up; try again with a new key only if doing it twice would do no harm.")
    return {
        "done": f"Done. Result: {json.dumps(s['result'], ensure_ascii=False)}",
        "waiting": f"Not done yet: it waits for a person's yes (request {s['id'][:12]}). Ask them to run `{'sudo ' if s.get('by_root') else ''}{COMMAND} approve {s['id'][:12]}`; only they can. Go on with other work. To see the answer, call again with the same key {key}; a new key would ask a second time.",
        "allowed": f"Allowed and not run yet. Call again with the same key {key} to run it.",
        "denied": f"A person said no ({s['denied_by']}). It was not done and will not be. Do not ask again under another key.",
        "started": f"It was started and its end is not recorded: it is running now, or the broker stopped in the middle (request {s['id'][:12]}). Ask again with the same key {key} in a while; if it stays so, a person has to find out. Do not do it another way.",
        "failed": f"It failed: {s['reason']}. {again}",
    }[s["status"]]


def mcp(broker, lines, out):
    """The Model Context Protocol, the part a tool server needs: one JSON-RPC message on each line."""
    def tell(rid, **what):
        out.write(json.dumps({"jsonrpc": "2.0", "id": rid, **what}) + "\n")
        out.flush()

    def schema(t):
        return {"type": "object", "required": ["args", "key"], "properties": {
            "args": t["args"] or {"type": "object"},
            "key": {"type": "string", "minLength": 1, "description": "Your own name for this step, such as invoice-1042. The same key is the same call: repeating it is safe and never does it twice."}}}

    for line in lines:
        if not line.strip():
            continue
        try:
            m = json.loads(line)
            method, rid, params = m.get("method"), m.get("id"), m.get("params") or {}
        except (ValueError, AttributeError, RecursionError):
            tell(None, error={"code": -32700, "message": "not a JSON-RPC message"})
            continue
        if rid is None:
            continue  # a notification: nothing to answer
        if not isinstance(params, dict) or not isinstance(params.get("arguments") or {}, dict):
            tell(rid, error={"code": -32602, "message": "params, and the arguments in them, are objects with names: {\"name\": ..., \"arguments\": {\"args\": ..., \"key\": ...}}"})
            continue
        if method == "initialize":
            tell(rid, result={"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                              "serverInfo": {"name": "uncode-broker", "version": "1"}})
        elif method == "ping":
            tell(rid, result={})
        elif method == "tools/list":
            try:
                tell(rid, result={"tools": [{"name": t["name"], "inputSchema": schema(t), "description": " ".join(filter(None, [
                    t["about"], f"Needs a yes from {', '.join(t['approvers'])} first." if t["approvers"] else ""]))} for t in broker.tools()]})
            except (BrokerError, OSError) as err:
                tell(rid, error={"code": -32000, "message": str(err)})
        elif method == "tools/call":
            given = params.get("arguments") or {}
            try:
                odd = sorted(set(given) - {"args", "key"})
                if odd:
                    raise ValueError(f"{', '.join(map(ascii, odd))} is not a name here, and nothing was asked. What the tool gets goes into args: {{\"args\": {{...}}, \"key\": \"...\"}}")
                s = broker.call(params.get("name"), given.get("args"), given.get("key"))
                text, bad = in_words(s), s["status"] in ("denied", "failed", "started")
            except (BrokerError, OSError, ValueError) as err:
                text, bad = f"Refused: {err}", True
            tell(rid, result={"content": [{"type": "text", "text": text}], "isError": bad})
        else:
            tell(rid, error={"code": -32601, "message": f"no method {method}"})


if __name__ == "__main__":
    if sys.argv[1:2] != ["mcp"] or len(sys.argv) > 3:
        sys.exit(__doc__)
    mcp(Broker(*sys.argv[2:]), sys.stdin, sys.stdout)
