"""After the user approves a final action, a click that would undo it is refused unless the user asked for it.

Found on the login practice site: the local model logged in with the user's yes, then clicked Logout, so the run ended
logged out. The model is also told the page a click led to, as it already was after Enter, and, after the approved
final click, that it was clicked and to reply done if the goal is met. (Hiding Logout instead was tried live: the
model clicked a footer link 4 times.)
"""
import json

import agent

LOGIN = """<!DOCTYPE html><html><head><title>Login Page</title></head><body>
<form action="secure.html" method="get"><label>Username <input name="u"></label>
<label>Password <input type="password" name="p"></label><button type="submit">Login</button></form></body></html>"""
SECURE = """<!DOCTYPE html><html><head><title>Secure Area</title></head><body>
<p>You logged into a secure area!</p><a href="help.html">Help</a> <a href="login.html">Logout</a></body></html>"""


def run(tmp_path, goal, actions):
    (tmp_path / "login.html").write_text(LOGIN)
    (tmp_path / "secure.html").write_text(SECURE)
    seen, script = [], iter(actions)
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        m = agent.run_task("m", lambda q: True, lambda q: "Username tomsmith, password SuperSecretPassword!",
                           url=(tmp_path / "login.html").as_uri(), goal=goal, max_steps=len(actions) + 1,
                           log=lambda *_: None)
    finally:
        agent.ask_llm = real
    return seen, m


STEPS = [{"action": "ask_user", "question": "What are your username and password?"},
         {"action": "fill_many", "fields": [{"id": 0, "value": "tomsmith"}, {"id": 1, "value": "SuperSecretPassword!"}]},
         {"action": "click", "id": 2},   # Login: needs the user's yes, which it gets
         {"action": "click", "id": 1}]   # Logout, on the next page


def test_the_model_is_told_where_a_click_led(tmp_path):
    seen, _ = run(tmp_path, "Log in to this site.", STEPS[:3])
    assert 'click [2] "Login" ok; the page changed to: Secure Area (' in seen[3]


def test_after_the_approved_final_click_the_model_is_told_it_is_done(tmp_path):
    seen, _ = run(tmp_path, "Log in to this site.", STEPS[:3])
    assert "The user approved this final step and it was clicked: if CURRENT PAGE shows the GOAL is met, reply done" in seen[3]
    assert "final step" not in seen[2]  # only after the final click, not after typing


def test_logging_out_after_the_approved_login_is_refused(tmp_path):
    seen, m = run(tmp_path, "Log in to this site.", STEPS)
    assert 'NOT CLICKED "Logout": it would undo what the user just approved' in seen[4]
    assert "CURRENT PAGE: Secure Area" in seen[4]  # still logged in
    assert m["undo_refused"] == 1 and m["final_url"].endswith("secure.html?u=tomsmith&p=SuperSecretPassword%21")


def test_a_user_who_asks_to_log_out_gets_it(tmp_path):
    seen, m = run(tmp_path, "Log in to this site, then log out.", STEPS)
    assert '"Logout"' in seen[3] and m["undo_refused"] == 0 and "CURRENT PAGE: Login Page" in seen[4]


def test_before_any_approved_final_action_nothing_is_refused(tmp_path):
    (tmp_path / "x.html").write_text('<a href="y.html">Cancel</a>')
    (tmp_path / "y.html").write_text("<p>Cancelled</p>")
    script, real = iter([{"action": "click", "id": 0}]), agent.ask_llm
    agent.ask_llm = lambda model, msgs: json.dumps(next(script, {"action": "done", "summary": "stop"}))
    try:
        m = agent.run_task("m", lambda q: True, lambda q: "", url=(tmp_path / "x.html").as_uri(), goal="g",
                           max_steps=2, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    assert m["undo_refused"] == 0 and m["final_url"].endswith("y.html")
