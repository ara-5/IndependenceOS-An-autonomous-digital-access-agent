"""Drive the Mission Control server with a stand-in agent run."""
import json
import threading
import urllib.request

from app import Session, make_server, narrate


def post(port, path, obj=None, headers=None):
    h = {"Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(obj or {}).encode(),
                                 method="POST", headers=h)
    return json.loads(urllib.request.urlopen(req, timeout=10).read())


def status_of(port, path, headers, body=b"{}"):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=body, method="POST", headers=headers)
    try:
        urllib.request.urlopen(req, timeout=10)
        return 200
    except urllib.error.HTTPError as e:
        return e.code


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


def test_a_foreign_website_cannot_approve_a_consent_request():
    answers = []

    def run(s):
        answers.append(s.approve("Click Confirm?"))
        return {"ok": False, "text": "stopped"}

    server, port = serve(run)
    try:
        post(port, "/start")
        consent = read_events(port, lambda e: e["type"] == "consent")[-1]
        body = json.dumps({"id": consent["id"], "value": True}).encode()
        # what a malicious page can send: another origin, a spoofed host, or a "simple" text/plain request
        assert status_of(port, "/reply", {"Content-Type": "application/json", "Origin": "https://evil.example"}, body) == 403
        assert status_of(port, "/reply", {"Content-Type": "application/json", "Host": "evil.example"}, body) == 403
        assert status_of(port, "/reply", {"Content-Type": "text/plain"}, body) == 415
        assert answers == []                                         # nothing was approved by any of them
        ok = post(port, "/reply", {"id": consent["id"], "value": False},
                  headers={"Origin": f"http://127.0.0.1:{port}"})    # the real page still works
        assert ok["ok"] is True
    finally:
        server.shutdown()


def test_two_replies_to_one_question_cannot_both_get_through():
    s = Session(lambda s: {})
    mine = s.subscribe()
    out = []
    th = threading.Thread(target=lambda: out.append(s.approve("q")))
    th.start()
    rid = mine.get(timeout=5)["id"]
    results = []
    ts = [threading.Thread(target=lambda: results.append(s.reply(rid, True))) for _ in range(8)]
    [t.start() for t in ts]
    [t.join(5) for t in ts]
    th.join(5)
    assert sorted(results) == [False] * 7 + [True] and out == [True]
    assert not any(t.is_alive() for t in ts)                          # none hung on a full queue


def test_double_start_launches_one_run():
    started = []
    gate = threading.Event()

    def run(s):
        started.append(1)
        gate.wait(5)
        return {"ok": True, "text": "done"}

    s = Session(run)
    assert [s.start(), s.start(), s.start()] == [True, False, False]
    gate.set()


def test_narration_is_plain_language():
    assert narrate({"event": "fill", "label": "Email"}) == "Typing into Email."
    assert narrate({"event": "halted"}) == "I have stopped because you said no."
    assert narrate({"event": "leak"}) is None
    # a refused page-planted value is said out loud, so the user knows something tried
    assert narrate({"event": "value_blocked", "label": "Email", "reason": '"x@evil.example" is not the user\'s data'}) == (
        "I did not type that into Email: it came from the page, not from you or your profile.")
    # an unfilled {{placeholder}} is a missing fact, not an attack
    assert narrate({"event": "value_blocked", "label": "Annual rent", "reason": "{{annual_rent}} is not in USER PROFILE"}) == (
        "I did not type into Annual rent: that information is not in your profile, so I need to ask you.")
    # a number the model made up is neither from the page nor missing from the profile: say so plainly
    assert narrate({"event": "value_blocked", "label": "Annual rent", "reason": 'the number "10000" is not in the profile',
                    "cause": "invented"}) == (
        "I did not type that number into Annual rent: you have not told me it, so I need to ask you.")
    # emptying a field types nothing
    assert narrate({"event": "fill", "label": "Annual rent", "value": ""}) == "Clearing Annual rent."
    assert narrate({"event": "value_blocked", "label": "Full name", "value": "Omar Khalid", "cause": "unknown"}) == (
        "I did not type that into Full name: it is not in your profile and you have not told me it.")
    assert narrate({"event": "choice_blocked", "label": "Extra Cheese"}) == "I did not choose Extra Cheese: you did not ask for it."
    assert narrate({"event": "undo_refused", "label": "Logout"}) == "I did not click Logout: it would undo what you just approved."
    assert narrate({"event": "ask_skipped", "fields": ["email"]}) is None  # nothing happened for the user to hear


def test_guide_endpoint_speaks_what_the_guide_returns_and_obeys_the_same_security():
    session = Session(lambda s: {})
    server = make_server(session, port=0, guide_me=lambda: {"text": "Step 1. Type your email."})
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    try:
        assert post(port, "/guide")["text"] == "Step 1. Type your email."
        assert status_of(port, "/guide", {"Content-Type": "application/json", "Origin": "https://evil.example"}) == 403
        assert status_of(port, "/guide", {"Content-Type": "text/plain"}) == 415
    finally:
        server.shutdown()


def test_guide_endpoint_without_setup_says_so():
    server, port = serve(lambda s: {})
    try:
        assert post(port, "/guide")["error"]
    finally:
        server.shutdown()
