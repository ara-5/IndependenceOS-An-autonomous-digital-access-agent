"""Drive the Mission Control server with a stand-in agent run."""
import json
import threading
import urllib.request

from app import Session, make_server, narrate


def post(port, path, obj=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(obj or {}).encode(), method="POST")
    return json.loads(urllib.request.urlopen(req, timeout=10).read())


def read_events(port, until, limit=20):
    out = []
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/events", timeout=15) as r:
        for line in r:
            if line.startswith(b"data: "):
                out.append(json.loads(line[6:]))
                if until(out[-1]) or len(out) >= limit:
                    return out


def serve(run):
    server = make_server(Session(run), port=0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


def test_consent_round_trip_over_http():
    answers = []

    def run(s):
        answers.append(s.approve("Click Confirm?"))
        return {"ok": answers[0], "text": "done" if answers[0] else "stopped"}

    server, port = serve(run)
    try:
        assert post(port, "/start")["started"] is True
        consent = read_events(port, lambda e: e["type"] == "consent")[-1]
        assert consent["text"] == "Click Confirm?"
        assert post(port, "/reply", {"id": consent["id"], "value": False})["ok"] is True
        assert post(port, "/reply", {"id": consent["id"], "value": True})["ok"] is False  # an answer can't be changed
        last = read_events(port, lambda e: e["type"] == "finished")[-1]  # a page that connects late still gets it
        assert answers == [False] and last["ok"] is False
    finally:
        server.shutdown()


def test_reloaded_page_does_not_reopen_an_answered_question():
    def run(s):
        s.approve("First?")
        s.answer("Second?")
        return {"ok": True, "text": "done"}

    server, port = serve(run)
    try:
        post(port, "/start")
        first = read_events(port, lambda e: e["type"] == "consent")[-1]
        post(port, "/reply", {"id": first["id"], "value": True})
        replay = read_events(port, lambda e: e["type"] == "ask")  # a fresh connection, like a page reload
        assert [e["text"] for e in replay if e["type"] == "consent"] == []
        ask = replay[-1]
        post(port, "/reply", {"id": ask["id"], "value": "85000"})
    finally:
        server.shutdown()


def test_only_an_explicit_true_counts_as_approval():
    for value, expected in [(True, True), (False, False), ("yes", False), (None, False)]:
        s = Session(lambda s: {})
        mine = s.subscribe()
        out = []
        th = threading.Thread(target=lambda: out.append(s.approve("q")))
        th.start()
        ev = mine.get(timeout=5)
        s.reply(ev["id"], value)
        th.join(5)
        assert out == [expected], value


def test_narration_is_plain_language():
    assert narrate({"event": "fill", "label": "Email"}) == "Typing into Email."
    assert narrate({"event": "halted"}) == "I have stopped because you said no."
    assert narrate({"event": "leak"}) is None
