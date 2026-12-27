"""A ready tool for a setup file: one HTTP request, with a password that the agent does not get.

  from uncode.ready import request
  TOOLS = {"pay": request("POST", "https://bank.example/payments", {"to": "[a-z0-9-]{1,40}", "euros": range(1, 501)},
                          {"Authorization": "Bearer " + TOKEN}, rule="money", about="Pay an invoice, up to 500 euros.")}

The agent fills in the args that are named here, and chooses nothing else: not the server, not a
header, not one more field. An arg is a text that matches its pattern whole, or a whole number in its
range. One that stands in the address as {name} goes there, encoded; the others are sent as one flat
JSON object. For a form, a field inside a field, a fixed field or a header made from an arg, write the
tool as a function, as broker/example_setup.py does.

Put the password in a header. A header value of 8 characters or more is taken out of whatever the
server says, unless it comes back encoded.
"""
import contextlib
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
MAX_WHY = 500             # and of an answer that says no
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
    if re.search("[^!-~]|[{}#]", re.sub(r"\{\w+\}", "", url)):
        raise ValueError("the address has a space, a letter that is not ASCII, a # or a brace that is not around a {name}")
    if any(not isinstance(may, (str, range)) for may in args.values()):
        raise ValueError("an arg is given a pattern (a text) or a range")
    rules = {name: re.compile(may) if isinstance(may, str) else may for name, may in args.items()}
    here = [urllib.request.ProxyHandler({})] if at.scheme == "http" else []
    opener = urllib.request.build_opener(_Stay, *here)
    hidden = sorted({part for value in headers.values() for part in (value, value.partition(" ")[2]) if len(part) >= 8}, key=len, reverse=True)
    hide = re.compile("|".join(map(re.escape, hidden)).encode() or b"(?!)")

    def said(answer, most):
        """What the server said, and whether there was more. A password that stands across the end is
        read whole, and the text ends before it: its first half alone would not be recognised."""
        text = answer.read(most + max(map(len, hidden), default=1))
        end = next((m.start() for m in hide.finditer(text) if m.start() < most < m.end()), most)
        return hide.sub(b"[hidden]", text[:end]).decode("utf-8", "replace"), len(text) > most

    def made(given):
        """The request with these args, or a ValueError that says what does not fit. The broker asks it before a person is asked."""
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
        return urllib.request.Request(where, body, {**({"Content-Type": "application/json"} if rest else {}), **headers}, method=method)

    def send(given):
        ask = made(given)
        try:
            with opener.open(ask, timeout=SECONDS) as answer:
                text, more = said(answer, MAX_ANSWER)
                return {"status": answer.status, "answer": text, **({"cut": True} if more else {})}
        except urllib.error.HTTPError as err:
            with err:
                why = f"the server answered {err.code}"
                if err.code < 400:
                    why += f" and points to another place, which is not followed; {PERHAPS}"
                else:  # the log keeps 300 characters of a reason, so what the server said comes last
                    why += f"; {PERHAPS}" if err.code >= 500 else ""
                    with contextlib.suppress(OSError, http.client.HTTPException):  # it may stop in the middle of saying why
                        why += f": {said(err, MAX_WHY)[0]}"
        except (OSError, http.client.HTTPException) as err:
            cause = getattr(err, "reason", err)
            never = isinstance(cause, (ConnectionRefusedError, socket.gaierror, ssl.SSLCertVerificationError))
            why = f"no connection, so nothing was sent ({cause})" if never else f"no whole answer came ({type(cause).__name__}); {PERHAPS}"
        raise RuntimeError(why)

    schema = {name: {"type": "string", "description": f"matches {may}"} if isinstance(may, str) else {"type": "integer", "minimum": may[0], "maximum": may[-1]}
              for name, may in args.items()}
    return {"fn": send, "fits": lambda given: bool(made(given)), "rule": rule, "about": about, "args": {"type": "object", "properties": schema, "required": list(args), "additionalProperties": False}}
