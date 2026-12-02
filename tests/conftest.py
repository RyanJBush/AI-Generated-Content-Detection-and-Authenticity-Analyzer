import http.server
import importlib.util
import threading

import pytest

from litmus.offline import socket_guard

# Modules that import torch (directly or inside tests). A core-only install
# (`pip install -e .`, no [models] extra) skips them so plain `pytest` works.
TORCH_MODULES = (
    "test_binoculars_math.py",
    "test_profile_validation.py",
    "test_r1a_models.py",
    "test_r1b1_real.py",
)
HAVE_TORCH = importlib.util.find_spec("torch") is not None
collect_ignore = [] if HAVE_TORCH else list(TORCH_MODULES)


def pytest_report_header(config):
    if HAVE_TORCH:
        return "litmus: torch available; model test modules collected"
    return (
        "litmus: torch not installed; not collected: "
        + ", ".join(TORCH_MODULES)
        + " (install the [models] extra to run them)"
    )


@pytest.fixture(autouse=True)
def _loopback_only():
    # SPEC §7: the model-free suite runs with the socket guard active
    with socket_guard():
        yield


class _TrapServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port=0):
        super().__init__(("127.0.0.1", port), _TrapHandler)
        self.connections = []  # (client_address,) per accepted connection
        self.requests = []  # request paths seen
        self._lock = threading.Lock()

    def process_request(self, request, client_address):
        # Record at accept time, before any bytes are read
        with self._lock:
            self.connections.append(client_address)
        super().process_request(request, client_address)


class _TrapHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        with self.server._lock:
            self.server.requests.append(self.path)
        self.send_response(404)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


class Trap:
    def __init__(self, server):
        self._server = server
        self.host, self.port = server.server_address[:2]
        self.url = f"http://{self.host}:{self.port}"

    @property
    def connections(self):
        with self._server._lock:
            return list(self._server.connections)

    @property
    def requests(self):
        with self._server._lock:
            return list(self._server.requests)


@pytest.fixture
def trap():
    """Loopback HTTP listener on 127.0.0.1:<random port> recording connections."""
    yield from _serve(_TrapServer())


@pytest.fixture
def c2pa_fixture_trap():
    """Loopback trap on the fixed port named by the committed C2PA
    remote-reference fixture (tests/fixtures/c2pa/manifest.json)."""
    import json
    import pathlib

    manifest = json.loads((pathlib.Path(__file__).parent / "fixtures" / "c2pa"
                           / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["trap"]["host"] == "127.0.0.1"
    yield from _serve(_TrapServer(manifest["trap"]["port"]))


def _serve(server):
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield Trap(server)
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
