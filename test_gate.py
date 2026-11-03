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
