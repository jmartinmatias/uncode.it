"""What goes along when an answer is a redirect."""

import asyncio
import importlib.util
import os
import sys

import pytest

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_l3_api_client_redirects', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules['test_l3_api_client_redirects'] = _mod
_spec.loader.exec_module(_mod)


# ─── Redirects (25 Dec 2026): urllib took every header along, the token too, to any host ──────

class _TwoPlaces:
    """An API on 127.0.0.1 that redirects, and another place, localhost, which it sends us to."""

    def __enter__(self):
        import http.server
        import threading
        got = self.got = {}

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                to = {'/away': f'http://localhost:{self.server.server_port}/collect', '/moved': '/here'}.get(self.path)
                if to:
                    self.send_response(302)
                    self.send_header('Location', to)
                    self.end_headers()
                    return
                got[self.path] = {k.lower(): v for k, v in self.headers.items()}
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"ok": true}')

            def log_message(self, *args):
                pass
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.base = f'http://127.0.0.1:{self.server.server_port}'
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.server.shutdown()
        self.server.server_close()


@pytest.mark.parametrize('auth, header', [
    (_mod.BearerAuth('my-token'), 'authorization'), (_mod.ApiKeyAuth('X-API-Key', 'my-key'), 'x-api-key')])
def test_a_redirect_to_another_host_does_not_take_the_credential_along(auth, header):
    with _TwoPlaces() as two:
        client = _mod.ApiClient.create(_mod.ApiClientOptions(base_url=two.base, auth=auth, max_attempts=1))
        away, moved = asyncio.run(client.get('/away')), asyncio.run(client.get('/moved'))
        assert type(away).__name__ == type(moved).__name__ == 'Ok'
        assert header not in two.got['/collect']
        assert header in two.got['/here']


def test_only_web_urls_are_fetched(tmp_path):
    (tmp_path / 'f.json').write_text('{"local": "file"}')
    answer = asyncio.run(_mod.ApiClient.create(_mod.ApiClientOptions(max_attempts=1)).get((tmp_path / 'f.json').as_uri()))
    assert type(answer).__name__ == 'Err' and answer.error.code == 'NETWORK_ERROR'
