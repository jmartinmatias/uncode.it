#!/usr/bin/env python3
"""What an agent could slip through a ready tool, tried against a server on this machine.

  python3 broker/test_ready.py
"""
import http.server
import json
import os
import socket
import sys
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import ready  # noqa: E402

SECRET = "token-4711"
KEY = {"Authorization": "Bearer " + SECRET}


class World(http.server.BaseHTTPRequestHandler):
    """A server that writes down what it hears. /elsewhere sends its caller to another server."""
    heard, other = [], ""

    def do(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
        self.heard.append((self.command, self.path, body, self.headers.get("Authorization")))
        if self.path == "/hangs-up":
            return
        code = {"/elsewhere": 302, "/after": 303, "/no": 403, "/breaks": 503}.get(self.path, 200)
        out = b"x" * 40_000 if self.path == "/long" else b"you sent " + (self.headers.get("Authorization") or "nothing").encode() if code >= 400 else b'{"ok": 1}'
        self.send_response(code)
        if code in (302, 303):
            self.send_header("Location", self.other)
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = do_DELETE = do
    log_message = lambda self, *a: None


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
        with self.assertRaises(ValueError):
            self.tool(method, path, args)(given)
        self.assertEqual(World.heard, [], given)

    def test_one_request_with_the_password_and_the_args(self):
        got = self.tool("POST", "/people/{who}?note={note}", {"who": ".+", "note": ".*", "euros": range(1, 501)})({"who": "a/b?c#d%2e", "note": "x&y=1", "euros": 80})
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
        with self.assertRaisesRegex(RuntimeError, "no whole answer came .*may have been done"):
            self.tool(path="/hangs-up")({})
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            shut = ready.request("POST", f"http://127.0.0.1:{s.getsockname()[1]}/pay", rule="r")["fn"]
            with self.assertRaisesRegex(RuntimeError, "nothing was sent"):
                shut({})

    def test_a_long_answer_is_cut(self):
        got = self.tool("GET", "/long")({})
        self.assertEqual((len(got["answer"]), got["cut"]), (ready.MAX_ANSWER, True))

    def test_what_the_owner_may_not_write(self):
        for method, url, args in (("GET", "http://bank.example/x", {}), ("GET", "ftp://bank.example/x", {}), ("GET", "https://{who}.example/", {"who": ".*"}),
                                  ("GET", "https://me:pw@bank.example/", {}), ("GET", "https:///x", {}), ("GET", "https://bank.example/{id}", {}),
                                  ("GET", "https://bank.example/", {"id": ".*"}), ("POST", "https://bank.example/", {"id": 7})):
            with self.assertRaises(ValueError, msg=url):
                ready.request(method, url, args, rule="r")

    def test_the_agent_reads_what_the_args_are(self):
        tool = ready.request("POST", "https://bank.example/", {"to": "[a-z]+", "euros": range(1, 501)}, rule="money", about="Pay.")
        self.assertEqual({k: v for k, v in tool.items() if k != "fn"}, {"rule": "money", "about": "Pay.", "args": {
            "type": "object", "required": ["to", "euros"], "additionalProperties": False,
            "properties": {"to": {"type": "string", "description": "matches [a-z]+"}, "euros": {"type": "integer", "minimum": 1, "maximum": 500}}}})
        json.dumps(tool["args"])


if __name__ == "__main__":
    unittest.main()
