"""Local browser chat for the existing engine; no third-party UI dependencies."""
import argparse
import json
import math
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import secrets
import threading
import re
import urllib.error
from urllib.parse import urlsplit

from pulse.engine import Engine
from pulse.provider import Client, ProviderError, duration_seconds, load_env

ROOT = Path(__file__).resolve().parent
MAX_BODY = 65_536


def provider_failure(error, client):
    """Translate known failure categories, never echo upstream text or secrets."""
    upstream = error.__context__
    status = upstream.code if isinstance(upstream, urllib.error.HTTPError) else None
    code, retry = "provider_unavailable", None
    provider = "Groq" if client.provider == "groq" else "OpenRouter"
    message = f"{provider} could not complete this request. Check the connection or try again later."
    if status == 429:
        code = "provider_rate_limit"
        unit = None
        try:
            # Read a bounded error body only to classify it. It is never returned.
            body = json.loads(upstream.read(8192))
            detail = str((body.get("error") or {}).get("message", "")).lower()
            unit = next((s for s in ("tokens per day", "tokens per minute", "requests per day", "requests per minute") if s in detail), None)
            hint = re.search(r"try again in ((?:[0-9]+(?:\.[0-9]+)?(?:ms|[hms]))+)", detail)
            raw_retry = upstream.headers.get("retry-after") if upstream.headers else None
            seconds = float(raw_retry) if raw_retry else duration_seconds(hint[1]) if hint else 0
            if math.isfinite(seconds) and 0 < seconds <= 604800:
                retry = math.ceil(seconds)
        except (ValueError, TypeError, AttributeError, OSError):
            pass
        quota = {"tokens per day": "daily token allowance", "tokens per minute": "per-minute token limit",
                 "requests per day": "daily request allowance", "requests per minute": "per-minute request limit"}.get(unit, "request or token limit")
        message = f"{provider}'s {quota} for this model has been reached."
        message += f" Try again in about {retry} seconds; available quota may only cover a few requests." if retry else " Wait for quota to recover, then try again."
        message += " Local price, opening-hours and lead-only questions can still work."
    elif status == 401:
        code = "provider_authentication"
        message = f"{provider} did not accept the API key. Check the key in .env, then restart the local server."
    elif status == 403:
        code = "provider_access"
        message = f"{provider} denied access to this request. Check model and account access."
    elif status == 404:
        code = "provider_model_unavailable"
        message = f"{provider} could not find the configured model. Check the model setting."
    elif str(error).startswith("Incomplete model output:"):
        code = "provider_incomplete_output"
        message = f"{provider} returned an incomplete reply. No answer was accepted; try again later."
    return {"error": message + " Your message is kept in the input box and has not been added to conversation history.",
            "code": code, "retry_after_s": retry}


def conversation(data):
    if not isinstance(data, dict) or set(data) - {"message", "history"}:
        raise ValueError("Send a message and optional recent history.")
    message = data.get("message")
    if not isinstance(message, str) or not message.strip() or len(message) > 2000:
        raise ValueError("Enter a message of 1 to 2,000 characters.")
    history = data.get("history", [])
    if not isinstance(history, list) or len(history) > 8:
        raise ValueError("History must contain at most eight turns.")
    recent = []
    for turn in history:
        if (not isinstance(turn, dict) or set(turn) != {"role", "text"}
                or turn["role"] not in {"customer", "bot"}
                or not isinstance(turn["text"], str) or len(turn["text"]) > 2000):
            raise ValueError("Invalid chat history.")
        recent.append({"role": turn["role"], "text": turn["text"][:1200]})
    return message.strip(), recent


class ChatServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port, client):
        super().__init__(("127.0.0.1", port), ChatHandler)
        self.client = client
        self.engine = Engine(ROOT, client)
        self.lock = threading.Lock()
        self.token = secrets.token_urlsafe(32)


class ChatHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Do not write questions, contact details, tokens or request bodies to logs.
        pass

    def respond(self, status, payload, mime="application/json; charset=utf-8"):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8") if mime.startswith("application/json") else payload
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(body)

    def local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def do_GET(self):
        if not self.local_host():
            return self.respond(403, {"error": "Use the printed local address."})
        path = urlsplit(self.path).path
        if path == "/api/config":
            client = self.server.client
            return self.respond(200, {"token": self.server.token, "provider": client.provider,
                "model": client.model, "mock": client.mock})
        assets = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/app.css": ("app.css", "text/css; charset=utf-8"),
                  "/app.js": ("app.js", "text/javascript; charset=utf-8")}
        if path not in assets:
            return self.respond(404, {"error": "Page not found."})
        filename, mime = assets[path]
        self.respond(200, (ROOT / "ui" / filename).read_bytes(), mime)

    def do_POST(self):
        # Consume a bounded body before early rejections. Closing a Windows TCP
        # socket with unread request bytes can reset it before the error arrives.
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return self.respond(400, {"error": "Invalid request length."})
        if not 0 < length <= MAX_BODY:
            return self.respond(413, {"error": "This message is too large."})
        raw = self.rfile.read(length)
        port = self.server.server_port
        origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
        if (not self.local_host() or self.headers.get("Origin") not in origins
                or not secrets.compare_digest(self.headers.get("X-Chat-Token", ""), self.server.token)):
            return self.respond(403, {"error": "Reload the local chat page to reconnect."})
        if urlsplit(self.path).path != "/api/chat":
            return self.respond(404, {"error": "Endpoint not found."})
        if self.headers.get_content_type() != "application/json":
            return self.respond(415, {"error": "Expected JSON."})
        try:
            message, history = conversation(json.loads(raw))
        except (ValueError, UnicodeError):
            return self.respond(400, {"error": "Enter a valid message (up to 2,000 characters) and recent chat history."})
        # Shared provider pacing is serialized; histories belong to browser tabs.
        if not self.server.lock.acquire(blocking=False):
            return self.respond(429, {"error": "Another reply is in progress. Please try again shortly."})
        client = self.server.client
        try:
            before = len(client.steps)
            result = self.server.engine.handle(message, history)
            steps = client.records(before)
            usage = [s.get("input_tokens") for s in steps] + [s.get("output_tokens") for s in steps]
            public = {k: result.get(k) for k in ("status", "reply", "lead_fields", "language_mode", "validation_error", "route", "latency_s")}
            public.update({"sources": result.get("evidence", []), "api_calls": len(steps),
                "tokens": sum(usage) if all(v is not None for v in usage) else None,
                "mock": client.mock})
            self.respond(200, public)
        except ProviderError as exc:
            failure = provider_failure(exc, client)
            self.respond(429 if failure["code"] == "provider_rate_limit" else 503, failure)
        except Exception:
            self.respond(500, {"error": "The reply could not be completed. Check the local server and try again."})
        finally:
            client.steps.clear()
            self.server.lock.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("groq", "openrouter"), default="groq")
    parser.add_argument("--model", help="Explicit UI-only model override; provider free-model restrictions still apply")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--mock", action="store_true", help="No provider requests; model routes return placeholders")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Use a port between 1 and 65535.")
    load_env(ROOT / ".env")
    try:
        server = ChatServer(args.port, Client(mock=args.mock, provider=args.provider, model=args.model))
    except (ValueError, OSError) as exc:
        parser.exit(2, f"Cannot start chat: {exc}\n")
    print(f"Pulse chat: http://127.0.0.1:{server.server_port}", flush=True)
    print("MOCK: model replies are placeholders." if args.mock else f"LIVE: questions and recent context are sent to {args.provider} / {server.client.model}.", flush=True)
    print("Press Ctrl+C to stop. No chat transcript is written to disk.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
