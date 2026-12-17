"""Zero-dependency dev server: serves the frontend and a small JSON API.

Run from the backend directory:  python3 -m seating.api
Then open http://127.0.0.1:8000
"""
from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import seed
from .solver import solve

FRONTEND = Path(__file__).resolve().parent.parent.parent / "frontend"

STATE: dict = {}


def reset() -> None:
    guests, tables, rules = seed.demo_wedding()
    STATE.update(guests=guests, tables=tables, rules=rules, plan=None, late=0)


def _payload() -> dict:
    plan = STATE["plan"]
    return {
        "guests": [g.__dict__ for g in STATE["guests"]],
        "tables": [t.__dict__ for t in STATE["tables"]],
        "rules": [r.__dict__ for r in STATE["rules"]],
        "plan": None
        if plan is None
        else {
            "assignment": plan.assignment,
            "score": plan.score,
            "hard_violations": plan.hard_violations,
            "moved": plan.moved,
        },
    }


def _solve(churn: bool) -> None:
    prev = STATE["plan"].assignment if churn and STATE["plan"] else None
    STATE["plan"] = solve(
        STATE["guests"],
        STATE["tables"],
        STATE["rules"],
        prev=prev,
        churn_weight=25 if prev else 0,
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:  # noqa: A002 - stdlib signature
        pass  # keep the console quiet

    def _json(self, payload: dict, status: int = 200) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _static(self) -> None:
        rel = "index.html" if self.path in ("/", "") else self.path.lstrip("/")
        path = (FRONTEND / rel).resolve()
        if path.is_file() and FRONTEND.resolve() in path.parents:
            data = path.read_bytes()
            self.send_response(200)
            self.send_header(
                "Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            )
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_error(404)

    def do_GET(self) -> None:  # noqa: N802 - stdlib naming
        if self.path == "/api/event":
            self._json(_payload())
        else:
            self._static()

    def do_POST(self) -> None:  # noqa: N802 - stdlib naming
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/solve":
            _solve(churn=False)
            self._json(_payload())
        elif self.path == "/api/rsvp":
            name = (body.get("name") or "").strip() or "Mystery Guest"
            STATE["guests"].append(seed.late_guest(name, STATE["late"]))
            STATE["late"] += 1
            _solve(churn=True)
            self._json(_payload())
        elif self.path == "/api/reset":
            reset()
            self._json(_payload())
        else:
            self.send_error(404)


def main() -> None:
    reset()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    print("Shaadi Seating Solver -> http://127.0.0.1:8000")
    server.serve_forever()


if __name__ == "__main__":
    main()
