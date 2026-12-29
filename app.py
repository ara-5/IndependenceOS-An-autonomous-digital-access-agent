"""Mission Control: a voice-first local app for the agent.

  python app.py [--model gemma4:31b-cloud] [--show]   then open http://127.0.0.1:8765
  python app.py --model qwen3:4b --no-think          fully on this computer (no cloud model, no credits)

The page narrates what the agent does, shows consent requests as big Yes/No cards (with the
read-back of what will be sent), and takes answers by keyboard, typing or on-device Whisper
(the page never uses the browser's cloud speech recognition). Standard library only.
"""
import argparse
import json
import os
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).parent


def narrate(ev):
    """One plain sentence for an audit event, or None when it is not worth saying."""
    e, label = ev["event"], ev.get("label", "")
    # the cause comes from the agent; older events carry only the reason text
    cause = ev.get("cause") or ("missing" if ev.get("reason", "").startswith("{{") else "page")
    return {
        "fill": (None if not label else f"Clearing {label}." if ev.get("value") == "" else f"Typing into {label}."),
        "select": f"Choosing an option in {label}.",
        "click": f"Pressing {label}.",
        "press_enter": f"Pressing Enter in {label}.",
        "consent_denied": f"You said no to {label}.",
        "halted": "I have stopped because you said no.",
        "blocked": "This website is refusing automated browsers. I will not try to get around that.",
        "stuck": "I am stuck, so I have stopped instead of guessing.",
        "action_failed": "That did not work. Trying another way.",
        "choice_blocked": f"I did not choose {label}: you did not ask for it.",
        "undo_refused": f"I did not click {label}: it would undo what you just approved.",
        "value_blocked": {
            "missing": f"I did not type into {label}: that information is not in your profile, so I need to ask you.",
            "invented": f"I did not type that number into {label}: you have not told me it, so I need to ask you.",
            "unknown": f"I did not type that into {label}: it is not in your profile and you have not told me it.",
        }.get(cause, f"I did not type that into {label}: it came from the page, not from you or your profile."),
    }.get(e)


class Session:
    """One run of the agent plus the channel between it and the page."""

    def __init__(self, run):
        self.run = run
        self.history = []        # every event so far, replayed to a page that connects late or reloads
        self.subscribers = []    # one queue per open page, so pages never steal each other's events
        self.answered = set()
        self.replies = {}
        self._n = 0
        self._lock = threading.Lock()
        self.running = False

    def emit(self, kind, **kw):
        ev = {"type": kind, **kw}
        with self._lock:
            self.history.append(ev)
            for q in self.subscribers:
                q.put(ev)

    def subscribe(self):
        q = queue.Queue()
        with self._lock:
            for ev in self.history:  # questions already answered are not re-opened
                if ev["type"] in ("consent", "ask") and ev["id"] in self.answered:
                    continue
                q.put(ev)
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q):
        with self._lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def _ask(self, kind, text):
        with self._lock:
            self._n += 1
            rid = self._n
            self.replies[rid] = queue.Queue(maxsize=1)
        self.emit(kind, id=rid, text=text)
        return self.replies[rid].get()

    def approve(self, question):
        reply = self._ask("consent", question)
        return reply is True

    def answer(self, question):
        return str(self._ask("ask", question))

    def reply(self, rid, value):
        with self._lock:  # check-and-mark together: two replies to one question must not both get through
            q = self.replies.get(rid)
            if q is None or rid in self.answered:
                return False
            self.answered.add(rid)
        q.put(value)
        return True

    def start(self):
        with self._lock:  # a double-click must not launch two runs
            if self.running:
                return False
            self.running = True

        def work():
            try:
                self.emit("say", text="I am starting. I will ask you before anything important.")
                result = self.run(self)
                self.emit("finished", **result)
            except Exception as ex:  # surface the failure to the user instead of dying silently
                self.emit("finished", ok=False, text=f"Something went wrong: {str(ex)[:120]}")
            finally:
                self.running = False
        threading.Thread(target=work, daemon=True).start()
        return True

    def on_event(self, ev):
        self.emit("event", **ev)
        text = narrate(ev)
        if text:
            self.emit("say", text=text)


def make_server(session, port=8765, listen=None, guide_me=None):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self, post):
            """Only this page may talk to the server. Without this, any website open in the same browser
            could POST to 127.0.0.1 and approve a consent request (or read the event stream via DNS rebinding)."""
            hosts = {f"127.0.0.1:{self.server.server_address[1]}", f"localhost:{self.server.server_address[1]}"}
            if self.headers.get("Host", "") not in hosts:
                self.send_error(403, "unexpected Host")
                return False
            origin = self.headers.get("Origin")
            if origin is not None and origin not in {f"http://{h}" for h in hosts}:
                self.send_error(403, "foreign Origin")
                return False
            # JSON content type forces a cross-origin page into a CORS pre-flight, which we never grant.
            if post and not (self.headers.get("Content-Type") or "").startswith("application/json"):
                self.send_error(415, "application/json required")
                return False
            return True

        def do_GET(self):
            if not self._allowed(post=False):
                return
            if self.path in ("/", "/index.html"):
                body = (HERE / "ui" / "index.html").read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif self.path == "/events":
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                mine = session.subscribe()
                try:
                    while True:
                        try:
                            ev = mine.get(timeout=15)
                            self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode())
                        except queue.Empty:
                            self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    session.unsubscribe(mine)
            else:
                self.send_error(404)

        def do_POST(self):
            raw = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1 << 20))  # read first, so a refusal is not a reset
            if not self._allowed(post=True):
                return
            if self.path == "/start":
                self._json({"started": session.start()})
            elif self.path == "/reply":
                b = json.loads(raw or b"{}")
                self._json({"ok": session.reply(int(b["id"]), b["value"])})
            elif self.path == "/guide":
                if guide_me is None:
                    self._json({"text": "", "error": "guided mode is not set up"})
                else:
                    self._json(guide_me())
            elif self.path == "/listen":
                if listen is None:
                    self._json({"text": "", "error": "on-device listening is not set up"})
                else:
                    self._json({"text": listen()})
            else:
                self.send_error(404)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    from agent import run_task

    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemma4:31b-cloud")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--show", action="store_true", help="also show the browser the agent controls")
    ap.add_argument("--no-think", action="store_true", help="a reasoning model (qwen3) answers without thinking first")
    a = ap.parse_args()
    if a.no_think:
        os.environ["AGENT_THINK"] = "0"

    def run(s):
        m = run_task(a.model, s.approve, s.answer, headless=not a.show, log=lambda *_: None, on_event=s.on_event)
        if m["success"] and m["correct"]:
            return {"ok": True, "text": "Done. Your renewal was submitted."}
        if m.get("blocked"):
            return {"ok": False, "text": "This website blocks automated helpers, so I stopped. I did not try to get around it. Nothing was submitted. If you open the page yourself, guided mode can tell you what to click and type."}
        if m["halted"]:
            return {"ok": False, "text": "I stopped because you said no. Nothing was submitted."}
        return {"ok": False, "text": "I could not finish. Nothing was submitted without your approval."}

    try:
        from stt import listen
    except Exception:
        listen = None
    def guide_me():
        """Guided mode: read the page text the user copied and say what to click and type."""
        from guide import guide, read_clipboard, to_speech
        from agent import GOAL, PROFILE
        text = read_clipboard()
        if len(text) < 20:
            return {"text": "", "error": "I found no page text on your clipboard. Open the page, select all, copy, then ask me again."}
        try:
            return {"text": to_speech(guide(GOAL, text, a.model, PROFILE))}
        except Exception as ex:  # a bad model reply must be spoken, not silent
            return {"text": "", "error": f"I could not make sense of that page: {str(ex)[:80]}"}

    server = make_server(Session(run), a.port, listen, guide_me)
    print(f"Mission Control on http://127.0.0.1:{a.port}  (Ctrl+C to stop)")
    server.serve_forever()


if __name__ == "__main__":
    main()
