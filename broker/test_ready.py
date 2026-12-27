#!/usr/bin/env python3
"""What an agent could slip through a ready tool, tried against a server on this machine.

  python3 broker/test_ready.py
"""
import http.server
import json
import os
import re
import socket
import sys
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import broker  # noqa: E402
import ready  # noqa: E402

SECRET = "a-made-up-token-4711"
KEY = {"Authorization": "Bearer " + SECRET}


class World(http.server.BaseHTTPRequestHandler):
    """A server that writes down what it hears. /elsewhere sends its caller to another server, and
    /echo and /echo-no send back `before` and then the password, twice."""
    heard, other, before = [], "", 0

    def do(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        self.heard.append((self.command, self.path, body, self.headers.get("Authorization")))
        if self.path == "/hangs-up":
            return
        code = {"/elsewhere": 302, "/after": 303, "/no": 403, "/echo-no": 403, "/breaks": 503, "/stops": 503}.get(self.path, 200)
        out = b"x" * 40_000 if self.path == "/long" else b"you sent " + body.encode() if code >= 400 else b'{"ok": 1}'
        if self.path.startswith("/echo"):
            out = b"x" * self.before + f"{self.headers['Authorization']} {self.headers['X-Key']} {SECRET}".encode() + b"y" * 99
        self.send_response(code)
        if code in (302, 303):
            self.send_header("Location", self.other)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        if self.path == "/stops":  # in the middle of saying why
            self.wfile.write(out[:5])
            return self.go_on.wait(20)
        self.wfile.write(out)

    do_GET = do_POST = do_DELETE = do
    go_on = threading.Event()
    log_message = lambda self, *a: None


class Page(unittest.TestCase):
    """broker/README.md, "Rules and tools": until 27 Dec 2026 no page named the fields, and `needs` stood in an example alone."""
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(os.path.dirname(os.path.realpath(__file__)), "README.md"), encoding="utf-8") as fh:
            cls.text = fh.read().split("## Rules and tools")[1].split("\n## ")[0]

    def test_the_tables_name_every_field_and_no_other(self):
        rules, tools = (set(re.findall(r"^\| `(\w+)` \|", part, re.M)) for part in self.text.split("### A tool"))
        self.assertEqual((rules, tools), (broker.RULE_FIELDS, broker.TOOL_FIELDS))

    def test_the_example_asks_one_person_for_little_and_two_for_much(self):
        code = next(block for block in re.findall(r"```python\n(.*?)```", self.text, re.S) if "refund_large" in block)
        names = {"TOKEN": SECRET, "ANAS_KEY": "a", "BENS_KEY": "b"}
        with mock.patch.dict(sys.modules, {"uncode": mock.Mock(ready=ready), "uncode.ready": ready}):  # as in the package
            exec(code, names)
        may = {name: [euros for euros in (0, 1, 100, 101, 5000, 5001) if self.fits(tool, {"to": "c-17", "euros": euros})] for name, tool in names["TOOLS"].items()}
        self.assertEqual(may, {"refund": [1, 100], "refund_large": [101, 5000]})
        needs = {name: broker.gate._count(names["RULES"], tool["rule"]) for name, tool in names["TOOLS"].items()}
        self.assertEqual(needs, {"refund": 1, "refund_large": 2})
        self.assertTrue(all(set(rule) <= broker.RULE_FIELDS for rule in names["RULES"].values()) and all(set(tool) <= broker.TOOL_FIELDS for tool in names["TOOLS"].values()))

    def fits(self, tool, args):
        try:
            return tool["fits"](args)
        except ValueError:
            return False


class Ready(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servers = [http.server.ThreadingHTTPServer(("127.0.0.1", 0), World) for _ in range(2)]
        for s in cls.servers:
            threading.Thread(target=s.serve_forever, daemon=True).start()
        cls.at = f"http://127.0.0.1:{cls.servers[0].server_port}"
        World.other = f"http://localhost:{cls.servers[1].server_port}/stolen"

    @classmethod
    def tearDownClass(cls):
        for s in cls.servers:
            s.shutdown()
            s.server_close()

    def setUp(self):
        World.heard.clear()

    def tool(self, method="POST", path="/pay", args=None, headers=KEY):
        return ready.request(method, self.at + path, args, headers, rule="r")["fn"]

    def refused(self, given, args, path="/pay", method="POST"):
        tool = ready.request(method, self.at + path, args, KEY, rule="r")
        for step in ("fits", "fn"):  # the broker asks fits before a person is asked
            with self.assertRaises(ValueError):
                tool[step](given)
        self.assertEqual(World.heard, [], given)

    def test_one_request_with_the_password_and_the_args(self):
        tool = ready.request("POST", self.at + "/people/{who}?note={note}", {"who": ".+", "note": ".*", "euros": range(1, 501)}, KEY, rule="r")
        given = {"who": "a/b?c#d%2e", "note": "x&y=1", "euros": 80}
        self.assertIs(tool["fits"](given), True)
        self.assertEqual(World.heard, [])
        got = tool["fn"](given)
        self.assertEqual(got, {"status": 200, "answer": '{"ok": 1}'})
        self.assertEqual(World.heard, [("POST", "/people/a%2Fb%3Fc%23d%252e?note=x%26y%3D1", '{"euros": 80}', KEY["Authorization"])])

    def test_args_that_do_not_fit_are_not_sent(self):
        name = {"to": "[a-z-]{1,9}"}
        for bad in ({}, {"to": "acme", "from": "me"}, {"to": "ACME"}, {"to": "acme\n"}, {"to": "acme\nX-Admin: 1"}, {"to": ["acme"]}, {"to": None}, {"to": 7}, ["to"], None):
            self.refused(bad, name)
        for bad in (0, 501, 80.0, "80", True, None, [80], float("inf")):
            self.refused({"euros": bad}, {"euros": range(1, 501)})

    def test_a_name_in_the_address_stays_one_name(self):
        for bad in (".", "..", "../accounts", "a/../../accounts", "..\\accounts"):
            self.refused({"id": bad}, {"id": ".*"}, "/volumes/{id}", "DELETE")
        self.tool("DELETE", "/volumes/{id}", {"id": "(?s).*"})({"id": "a\r\nHost: evil"})
        self.assertEqual(World.heard[0][:2], ("DELETE", "/volumes/a%0D%0AHost%3A%20evil"))

    def test_a_redirect_is_not_followed_and_the_password_does_not_travel(self):
        for path in ("/elsewhere", "/after"):
            World.heard.clear()
            with self.assertRaisesRegex(RuntimeError, "not followed; it may have been done"):
                self.tool(path=path)({})
            self.assertEqual([h[1] for h in World.heard], [path])

    def test_a_password_with_a_line_break_is_refused_and_not_shown(self):
        for bad in (SECRET + "\n", SECRET + "\r\nX: 1", SECRET + " ", ""):
            with self.assertRaises(ValueError) as told:
                self.tool(headers={"Authorization": bad})
            self.assertNotIn("4711", str(told.exception))

    def test_an_error_says_whether_it_may_have_been_done(self):
        with self.assertRaisesRegex(RuntimeError, "^the server answered 403: you sent"):
            self.tool(path="/no")({})
        with self.assertRaisesRegex(RuntimeError, "answered 503; it may have been done"):
            self.tool(path="/breaks")({})
        with mock.patch.object(ready, "SECONDS", 0.2), self.assertRaisesRegex(RuntimeError, "answered 503; it may have been done"):
            self.tool(path="/stops")({})
        World.go_on.set()
        with self.assertRaisesRegex(RuntimeError, "no whole answer came .*may have been done"):
            self.tool(path="/hangs-up")({})
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            shut = ready.request("POST", f"http://127.0.0.1:{s.getsockname()[1]}/pay", rule="r")["fn"]
        with self.assertRaisesRegex(RuntimeError, "nothing was sent"):  # the socket is closed: while it is only bound, a Mac does not answer at all
            shut({})

    def test_no_part_of_a_password_comes_back(self):
        """Wherever the cut falls. A password that was cut first was left with its beginning (27 Dec 2026)."""
        for path, most in (("/echo", 100), ("/echo-no", 500)):
            with mock.patch.object(ready, "MAX_ANSWER", 100):
                send = self.tool("GET", path, headers={**KEY, "X-Key": "k-" + SECRET})
                for World.before in range(most - 75, most + 2):
                    try:
                        said = send({})["answer"]
                    except RuntimeError as err:
                        said = str(err).partition("403: ")[2]
                    self.assertRegex(said, r"^x+(\[hidden\] ?)*y*$", (path, World.before))
                    self.assertLessEqual(len(said), most)
        World.before = 0
        self.assertEqual(self.tool("GET", "/echo", headers={**KEY, "X-Key": "short"})({})["answer"], "[hidden] short [hidden]" + "y" * 99)

    def test_a_long_answer_is_cut(self):
        got = self.tool("GET", "/long")({})
        self.assertEqual((len(got["answer"]), got["cut"]), (ready.MAX_ANSWER, True))

    def test_what_the_owner_may_not_write(self):
        for method, url, args in (("GET", "http://bank.example/x", {}), ("GET", "ftp://bank.example/x", {}), ("GET", "https://{who}.example/", {"who": ".*"}),
                                  ("GET", "https://me:pw@bank.example/", {}), ("GET", "https:///x", {}), ("GET", "https://bank.example/{id}", {}),
                                  ("GET", "https://bank.example/", {"id": ".*"}), ("POST", "https://bank.example/", {"id": 7}),
                                  ("DELETE", "https://bank.example/{the-id}", {"the-id": ".*"}), ("GET", "https://bank.example/{{id}}", {"id": ".*"}),
                                  ("GET", "https://bank.example/a b", {}), ("GET", "https://bank.example/a\nb", {}), ("GET", "https://bank.example/\u00e4", {}),
                                  ("GET", "https://bank.example/#{id}", {"id": ".*"})):
            with self.assertRaises(ValueError, msg=url):
                ready.request(method, url, args, rule="r")

    def test_the_agent_reads_what_the_args_are(self):
        tool = ready.request("POST", "https://bank.example/", {"to": "[a-z]+", "euros": range(1, 501)}, rule="money", about="Pay.")
        self.assertEqual({k: v for k, v in tool.items() if k not in ("fn", "fits")}, {"rule": "money", "about": "Pay.", "args": {
            "type": "object", "required": ["to", "euros"], "additionalProperties": False,
            "properties": {"to": {"type": "string", "description": "matches [a-z]+"}, "euros": {"type": "integer", "minimum": 1, "maximum": 500}}}})
        json.dumps(tool["args"])


if __name__ == "__main__":
    unittest.main()
