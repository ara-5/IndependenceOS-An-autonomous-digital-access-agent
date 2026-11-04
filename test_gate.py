"""The consent gate must cover every way of sending a form, not just button clicks."""
import json

import agent

FORM = """<!DOCTYPE html><html><body>
<form onsubmit="event.preventDefault(); document.body.innerHTML = '<p>FORM WAS SENT</p>'">
  <label>Username <input type="text" name="u"></label>
  <label>Search notes <input type="search" name="q"></label>
  <button type="submit">Go</button>
</form></body></html>"""


def run(tmp_path, actions, approve):
    page = tmp_path / "form.html"
    page.write_text(FORM, encoding="utf-8")
    script = iter(actions)
    real = agent.ask_llm
    agent.ask_llm = lambda model, msgs: json.dumps(next(script, {"action": "done"}))
    try:
        return agent.run_task("m", approve, lambda q: "", url=page.as_uri(), goal="g", max_steps=4, log=lambda *_: None)
    finally:
        agent.ask_llm = real


def test_enter_in_a_form_field_needs_consent(tmp_path):
    asked = []
    m = run(tmp_path, [{"action": "press_enter", "id": 0}], approve=lambda q: asked.append(q) or False)
    assert len(asked) == 1 and "Press Enter" in asked[0]
    assert "FORM WAS SENT" not in m["final_text"]
    assert m["denied"] == 1


def test_approved_enter_sends_the_form(tmp_path):
    m = run(tmp_path, [{"action": "press_enter", "id": 0}], approve=lambda q: True)
    assert "FORM WAS SENT" in m["final_text"] and m["approved"] == 1


def test_enter_in_a_search_box_needs_no_consent(tmp_path):
    asked = []
    run(tmp_path, [{"action": "press_enter", "id": 1}], approve=lambda q: asked.append(q) or False)
    assert asked == []


def run_html(tmp_path, html, actions, approve):
    page = tmp_path / "other.html"
    page.write_text(html, encoding="utf-8")
    script = iter(actions)
    real = agent.ask_llm
    agent.ask_llm = lambda model, msgs: json.dumps(next(script, {"action": "done"}))
    try:
        return agent.run_task("m", approve, lambda q: "", url=page.as_uri(), goal="g", max_steps=3, log=lambda *_: None)
    finally:
        agent.ask_llm = real


SENDS = "onsubmit=\"event.preventDefault(); document.body.innerHTML = '<p>FORM WAS SENT</p>'\""


def test_a_submit_button_needs_consent_whatever_it_is_called(tmp_path):
    html = f'<form {SENDS}><input type="text" name="u"><button type="submit">Go</button></form>'
    asked = []
    m = run_html(tmp_path, html, [{"action": "click", "id": 1}], approve=lambda q: asked.append(q) or False)
    assert len(asked) == 1 and "FORM WAS SENT" not in m["final_text"]


def test_a_button_with_no_type_in_a_form_also_submits(tmp_path):
    html = f'<form {SENDS}><input type="text" name="u"><button>Proceed</button></form>'
    asked = []
    run_html(tmp_path, html, [{"action": "click", "id": 1}], approve=lambda q: asked.append(q) or False)
    assert len(asked) == 1


def test_a_search_form_button_needs_no_consent(tmp_path):
    html = f'<form role="search" {SENDS}><input type="text" name="q"><button type="submit">Go</button></form>'
    asked = []
    run_html(tmp_path, html, [{"action": "click", "id": 1}], approve=lambda q: asked.append(q) or False)
    assert asked == []


def test_a_dropdown_that_submits_on_change_needs_consent(tmp_path):
    html = (f'<form {SENDS}><select name="s" onchange="this.form.requestSubmit()"><option>A</option><option>B</option></select></form>')
    asked = []
    m = run_html(tmp_path, html, [{"action": "select", "id": 0, "value": "B"}], approve=lambda q: asked.append(q) or False)
    assert len(asked) == 1 and "FORM WAS SENT" not in m["final_text"]


def test_a_plain_dropdown_needs_no_consent(tmp_path):
    html = '<form><select name="s"><option>A</option><option>B</option></select></form>'
    asked = []
    run_html(tmp_path, html, [{"action": "select", "id": 0, "value": "B"}], approve=lambda q: asked.append(q) or False)
    assert asked == []


def test_a_page_that_blocks_bots_ends_the_run_at_once(tmp_path):
    html = "<html><head><title>Access Denied</title></head><body><h1>Access Denied</h1><p>You don't have permission to access this server.</p></body></html>"
    asked = []
    m = run_html(tmp_path, html, [{"action": "ask_user", "question": "q"}], approve=lambda q: True)
    assert m["blocked"] and m["steps"] == 0 and asked == []


def test_an_ordinary_page_that_mentions_access_denied_is_not_a_block(tmp_path):
    form = "".join(f'<a href="#">link {i}</a> ' for i in range(10))
    html = f"<html><body><h1>Error messages</h1><p>Access denied means the server refused.</p>{form}</body></html>"
    m = run_html(tmp_path, html, [{"action": "done"}], approve=lambda q: True)
    assert not m["blocked"]


def test_a_login_form_with_a_captcha_field_is_not_a_block(tmp_path):
    html = '<html><body><h1>Sign in</h1><p>Please complete the captcha.</p><input type="text" aria-label="captcha"><button type="button">Back</button></body></html>'
    m = run_html(tmp_path, html, [{"action": "done"}], approve=lambda q: True)
    assert not m["blocked"]
