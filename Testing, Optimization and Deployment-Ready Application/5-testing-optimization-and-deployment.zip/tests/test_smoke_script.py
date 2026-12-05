import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("smoke", os.path.join(ROOT, "scripts", "smoke_test.py"))
smoke = importlib.util.module_from_spec(spec); spec.loader.exec_module(smoke)


def make_handler(broken_quiz=False):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def _send(self, code, body=None):
            self.send_response(code); self.send_header("Content-Type", "application/json"); self.end_headers()
            if body is not None: self.wfile.write(json.dumps(body).encode())
        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n)) if n else {}
        def do_GET(self):
            p = self.path
            if p == "/health": self._send(200, {"status": "ok"})
            elif p.startswith("/retention/"): self._send(200, {"status": "tracked"})
            elif p == "/progress": self._send(200, {"concepts": 1})
            else: self._send(404, {})
        def do_POST(self):
            b = self._body(); p = self.path
            if p == "/concepts": self._send(201, {"id": "c1"})
            elif p.endswith("/reviews"): self._send(201 if 0 <= b["score"] <= 100 else 422, {})
            elif p.startswith("/quiz/q1/submit"): self._send(200, {"total": 10})
            elif p.startswith("/quiz/"): self._send(200, {"quiz_id": "q1", "questions": [{}] * (9 if broken_quiz else 10)})
            else: self._send(404, {})
        def do_DELETE(self): self._send(204)
    return H


def serve(**kw):
    srv = HTTPServer(("127.0.0.1", 0), make_handler(**kw))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


def test_smoke_passes_on_healthy_api():
    srv, url = serve()
    try:
        res = smoke.run(url)
    finally:
        srv.shutdown()
    assert all(ok for _, ok, _ in res) and len(res) >= 8


def test_smoke_detects_wrong_quiz_size():
    srv, url = serve(broken_quiz=True)
    try:
        res = dict((n, ok) for n, ok, _ in smoke.run(url))
    finally:
        srv.shutdown()
    assert res["quiz has 10 questions"] is False
