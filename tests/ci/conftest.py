import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'frontend'), str(ROOT / 'src' / 'prediction NeuralNetwork'), str(ROOT)]
import server


@pytest.fixture
def offline_feed(monkeypatch):
    def unavailable(*args, **kwargs):
        raise URLError('Simulated feed outage')
    monkeypatch.setattr(server, 'urlopen', unavailable)


@pytest.fixture
def base_url():
    httpd = ThreadingHTTPServer(('127.0.0.1', 0), server.ParkingRequestHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{httpd.server_port}'
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)
