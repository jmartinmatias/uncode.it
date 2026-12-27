"""A ready tool for a setup file: one HTTP request, with a password that the agent never sees.

  from uncode.ready import request
  TOOLS = {"pay": request("POST", "https://bank.example/payments", {"to": "[a-z0-9-]{1,40}", "euros": range(1, 501)},
                          {"Authorization": "Bearer " + TOKEN}, rule="money", about="Pay an invoice, up to 500 euros.")}

The agent fills in the args that are named here, and chooses nothing else: not the server, not a
header, not one more field. An arg is a text that matches its pattern whole, or a whole number in its
range. One that stands in the address as {name} goes there, encoded; the others are sent as JSON.
Put the password in HIDE too: a server may send it back.
"""
import http.client
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request

SECONDS = 30              # how long the server may be silent
MAX_ANSWER = 16 * 1024    # bytes of an answer that go into the log
PERHAPS = "it may have been done all the same: look there before anyone asks again under a new key"


class _Stay(urllib.request.HTTPRedirectHandler):
    """Python follows a redirect with the password in its hand, to another server too."""
    def redirect_request(self, *a):
        return None


def request(method, url, args=None, headers=None, *, rule, about=""):
    """The tool, as TOOLS wants it."""
    args, headers = dict(args or {}), dict(headers or {})
    at = urllib.parse.urlsplit(url)
    named = re.findall(r"\{(\w+)\}", url)
    if not at.hostname or not (at.scheme == "https" or at.scheme == "http" and at.hostname in ("127.0.0.1", "::1", "localhost")) or set("{@") & set(at.netloc):
        raise ValueError("the address begins with https:// and a server that is written out (http:// only for this machine)")
    if set(named) - set(args) or method == "GET" and set(args) - set(named):
        raise ValueError(f"every {{name}} in the address of {method} {url} needs an arg, and a GET has no args but those")
    for name, value in headers.items():  # http.client would say so too, and show the password while it does
        if not re.fullmatch("[ -~]+", value) or value != value.strip():
            raise ValueError(f"the header {name} is empty, or has a line break or a space at its end: strip() what you read from a file")
    if any(not isinstance(may, (str, range)) for may in args.values()):
        raise ValueError("an arg is given a pattern (a text) or a range")
    rules = {name: re.compile(may) if isinstance(may, str) else may for name, may in args.items()}
    here = [urllib.request.ProxyHandler({})] if at.scheme == "http" else []
    opener = urllib.request.build_opener(_Stay, *here)

    def send(given):
        if not isinstance(given, dict) or set(given) != set(rules):
            raise ValueError(f"the args are {', '.join(rules) or 'none'}, all of them and no others")
        for name, may in rules.items():
            value = given[name]
            if isinstance(may, range) and (type(value) is not int or value not in may):
                raise ValueError(f"{name} is a whole number from {may[0]} to {may[-1]}")
            if not isinstance(may, range) and (not isinstance(value, str) or not may.fullmatch(value)):
                raise ValueError(f"{name} is a text that matches {may.pattern}")
            if name in named and {".", ".."} & set(re.split(r"[/\\]", str(value))):  # many servers decode %2F first
                raise ValueError(f"{name} would lead to another place on the server")
        where = re.sub(r"\{(\w+)\}", lambda m: urllib.parse.quote(str(given[m[1]]), safe=""), url)
        rest = {name: value for name, value in given.items() if name not in named}
        body = json.dumps(rest).encode() if rest else None
        ask = urllib.request.Request(where, body, {**({"Content-Type": "application/json"} if rest else {}), **headers}, method=method)
        try:
            with opener.open(ask, timeout=SECONDS) as answer:
                text = answer.read(MAX_ANSWER + 1)
                return {"status": answer.status, "answer": text[:MAX_ANSWER].decode("utf-8", "replace"), **({"cut": True} if len(text) > MAX_ANSWER else {})}
        except urllib.error.HTTPError as err:
            with err:
                why = f"the server answered {err.code}"
                if err.code < 400:
                    why += f" and points to another place, which is not followed; {PERHAPS}"
                else:  # the log keeps 300 characters of a reason, so what the server said comes last
                    why += (f"; {PERHAPS}" if err.code >= 500 else "") + f": {err.read(500).decode('utf-8', 'replace')}"
        except (OSError, http.client.HTTPException) as err:
            cause = getattr(err, "reason", err)
            never = isinstance(cause, (ConnectionRefusedError, socket.gaierror, ssl.SSLCertVerificationError))
            why = f"no connection, so nothing was sent ({cause})" if never else f"no whole answer came ({type(cause).__name__}); {PERHAPS}"
        raise RuntimeError(why)

    schema = {name: {"type": "string", "description": f"matches {may}"} if isinstance(may, str) else {"type": "integer", "minimum": may[0], "maximum": may[-1]}
              for name, may in args.items()}
    return {"fn": send, "rule": rule, "about": about, "args": {"type": "object", "properties": schema, "required": list(args), "additionalProperties": False}}
