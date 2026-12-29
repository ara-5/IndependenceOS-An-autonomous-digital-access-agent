"""fill_many fills several text fields in one turn, with real data restored locally and nothing else touched."""
import json

import agent

FORM = """<!DOCTYPE html><html><body>
<label>Name <input id="a" type="text"></label>
<label>Email <input id="b" type="text"></label>
<label>Agree <input id="c" type="checkbox"></label>
<button onclick="document.title = [a.value, b.value, c.checked].join('|')">Check</button>
</body></html>"""


def run(tmp_path, actions):
    page = tmp_path / "f.html"
    page.write_text(FORM, encoding="utf-8")
    script = iter(actions)
    real = agent.ask_llm
    agent.ask_llm = lambda model, msgs: json.dumps(next(script, {"action": "done"}))
    try:
        m = agent.run_task("m", lambda q: True, lambda q: "", url=page.as_uri(), goal="g", max_steps=4,
                           log=lambda *_: None)
    finally:
        agent.ask_llm = real
    return m


def test_fills_several_fields_in_one_turn_and_restores_placeholders(tmp_path):
    m = run(tmp_path, [{"action": "fill_many", "fields": [{"id": 0, "value": "{{full_name}}"},
                                                         {"id": 1, "value": "{{email}}"}]}])
    fills = [e for e in m["audit"] if e["event"] == "fill"]
    assert [e["value"] for e in fills] == ["{{full_name}}", "{{email}}"]  # the log keeps placeholders
    assert m["steps"] == 2 and m["bad_action"] == 0                      # one fill turn, one done turn
    assert m["leaks"] == 0


def test_checkbox_and_unknown_ids_are_rejected_not_typed_into(tmp_path):
    m = run(tmp_path, [{"action": "fill_many", "fields": [{"id": 2, "value": "x"}, {"id": 99, "value": "y"}]}])
    assert [e for e in m["audit"] if e["event"] == "fill"] == []
    assert m["bad_action"] == 2


def test_the_model_is_told_why_a_field_was_refused(tmp_path):
    seen = []
    page = tmp_path / "f.html"
    page.write_text(FORM, encoding="utf-8")
    script = iter([{"action": "fill_many", "fields": [{"id": 2, "value": "x"}]}])
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[1]["content"])
        return json.dumps(next(script, {"action": "done"}))
    agent.ask_llm = fake
    try:
        agent.run_task("m", lambda q: True, lambda q: "", url=page.as_uri(), goal="g", max_steps=3, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    assert "NOT DONE" in seen[1] and "separate click" in seen[1]


def test_repeating_the_same_fill_many_is_told_to_move_on_then_stops(tmp_path):
    same = {"action": "fill_many", "fields": [{"id": 0, "value": "Amira"}]}
    seen = []
    page = tmp_path / "f.html"
    page.write_text(FORM, encoding="utf-8")
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[1]["content"])
        return json.dumps(same)
    agent.ask_llm = fake
    try:
        m = agent.run_task("m", lambda q: True, lambda q: "", url=page.as_uri(), goal="g", max_steps=12,
                           log=lambda *_: None)
    finally:
        agent.ask_llm = real
    assert "Do NOT fill them again" in seen[2]
    assert m["stuck"] is True and m["steps"] <= 6   # first fill + 4 no-change turns, then it stops


def test_one_turn_re_sending_several_filled_fields_is_not_stuck(tmp_path):
    both = {"action": "fill_many", "fields": [{"id": 0, "value": "Amira"}, {"id": 1, "value": "B"}]}
    m = run(tmp_path, [both, both, {"action": "done"}])  # 2 no-op fields in ONE turn must count once
    assert m["stuck"] is False and m["noop_fills"] == 1
