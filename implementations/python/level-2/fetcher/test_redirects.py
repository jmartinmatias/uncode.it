"""What goes along when an answer is a redirect, and which URLs are fetched."""

import asyncio
import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_l2_fetcher_redirects', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules['test_l2_fetcher_redirects'] = _mod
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
                to = {'/away': f'http://localhost:{self.server.server_port}/collect', '/moved': '/here',
                      '/ftp': 'ftp://127.0.0.1:1/x'}.get(self.path)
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


def _get(url, **options):
    return asyncio.run(_mod.fetcher(url, _mod.FetchOptions(retry=None, **options)))


def test_a_redirect_to_another_host_does_not_take_the_credentials_along():
    with _TwoPlaces() as two:
        headers = {'Authorization': 'Bearer my-token', 'X-API-Key': 'my-key', 'Accept-Language': 'es'}
        for path in ('/away', '/moved'):
            assert type(_get(two.base + path, headers=headers)).__name__ == 'Ok'
        away, moved = two.got['/collect'], two.got['/here']
        assert 'authorization' not in away and 'x-api-key' not in away and away['accept-language'] == 'es'
        assert 'authorization' in moved and 'x-api-key' in moved


def test_follow_redirects_false_is_read():
    with _TwoPlaces() as two:
        answer = _get(two.base + '/away', follow_redirects=False)
        assert type(answer).__name__ == 'Err' and answer.error.status_code == 302 and two.got == {}


def test_a_file_url_is_refused(tmp_path):
    (tmp_path / 'f.txt').write_text('a file of this machine')
    answer = _get((tmp_path / 'f.txt').as_uri(), response_format='text')
    assert type(answer).__name__ == 'Err' and answer.error.type is _mod.FetchErrorType.VALIDATION


def test_a_redirect_to_an_ftp_url_is_not_followed():
    with _TwoPlaces() as two:
        answer = _get(two.base + '/ftp')
        assert type(answer).__name__ == 'Err' and 'only http and https' in answer.error.message
