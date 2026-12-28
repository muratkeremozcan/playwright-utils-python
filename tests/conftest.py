import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

pytest_plugins = ["pytester"]


@pytest.fixture
def http_stub():
    """Serve a finite sequence of recorded replies over a real loopback socket."""
    calls = []
    replies = []

    class Stub(BaseHTTPRequestHandler):
        def respond(self):
            request = self.rfile.read(int(self.headers.get("Content-Length", "0")))
            calls.append((self.command, self.path, dict(self.headers), request))
            status, media, body = replies.pop(0) if replies else (404, "text/plain", "")
            if not isinstance(body, bytes):
                body = json.dumps(body).encode() if media.endswith("json") else body.encode()
            self.send_response(status)
            self.send_header("Content-Type", media)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        do_GET = do_POST = do_PUT = do_PATCH = do_DELETE = do_HEAD = respond

        def log_message(self, *_):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True

    with Server(("127.0.0.1", 0), Stub) as server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", calls, replies
        finally:
            server.shutdown()
            thread.join()
