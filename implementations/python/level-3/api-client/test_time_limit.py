"""The time limit covers the whole answer, its body too (25 Dec 2026)."""

import asyncio
import gc
import http.server
import importlib.util
import os
import sys
import threading
import time

import pytest

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_l3_api_client_limit', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules['test_l3_api_client_limit'] = _mod
_spec.loader.exec_module(_mod)


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(503 if self.path == '/failing' else 200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', '40')
        self.end_headers()
        self.wfile.write(b'{"a": 1')
        self.wfile.flush()
        if self.path == '/cut':
            return
        for _ in range(100 if self.path != '/whole' else 32):
            if self.path != '/whole':
                time.sleep(0.05)
            try:
                self.wfile.write(b' ')
                self.wfile.flush()
            except OSError:
                return
        if self.path == '/whole':
            self.wfile.write(b'}')

    def log_message(self, *args):
        pass


@pytest.fixture
def base():
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{server.server_port}'
    server.shutdown()
    server.server_close()


def _get(base, path, timeout_ms):
    started = time.monotonic()
    answer = asyncio.run(_mod.ApiClient.create(
        _mod.ApiClientOptions(base_url=base, timeout_ms=timeout_ms, max_attempts=1)).get(path))
    return answer, time.monotonic() - started


@pytest.mark.parametrize('path', ['/slow', '/failing'])
def test_a_body_that_comes_a_byte_at_a_time_is_a_timeout(base, path):
    answer, took = _get(base, path, 300)  # the body takes 1.6 s, each byte 0.05 s
    assert type(answer).__name__ == 'Err' and answer.error.code == 'TIMEOUT' and took < 1.2


def test_a_whole_body_is_read_and_a_cut_one_is_an_error(base):
    whole, _ = _get(base, '/whole', 5000)
    cut, _ = _get(base, '/cut', 5000)
    assert type(whole).__name__ == 'Ok' and whole.value == {'a': 1}
    assert type(cut).__name__ == 'Err' and cut.error.code == 'NETWORK_ERROR'


def test_a_caller_that_gives_up_first_leaves_no_error_behind(base):
    seen = []

    async def main():
        asyncio.get_running_loop().set_exception_handler(lambda loop, context: seen.append(context))
        client = _mod.ApiClient.create(_mod.ApiClientOptions(base_url=base, timeout_ms=300, max_attempts=1))
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(client.get('/slow'), 0.1)
        await asyncio.sleep(0.6)  # the thread has met its own limit by now
        gc.collect()
    asyncio.run(main())
    assert seen == []
