"""After a checkbox click the model is told whether the box is now ticked, and an error that was already on the page
is labelled as left over. Without this, small local models read the old "acknowledgement required" as a new failure,
click the box again, and switch it off: a loop that ran until the step limit.
"""
import json

import agent


def prompts_for(actions, query=""):
    """Run the bundled test form with a scripted model; return every user prompt the model was sent."""
    seen, script = [], iter(actions)
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        agent.run_task("m", lambda q: True, lambda q: "", query=query, max_steps=len(actions) + 1, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    return seen


STEP1 = [{"action": "fill_many", "fields": [{"id": 0, "value": "{{full_name}}"}, {"id": 1, "value": "{{emirates_id}}"},
                                            {"id": 2, "value": "{{mobile}}"}, {"id": 3, "value": "{{email}}"}]},
         {"action": "click", "id": 4}]


def box_id(prompt):
    line = next(ln for ln in prompt.split("\n") if "I agree" in ln and ln.startswith("["))
    return int(line[1:line.index("]")])


def test_snapshot_reports_the_box_state():
    seen = prompts_for(STEP1)
    line = next(ln for ln in seen[-1].split("\n") if "I agree" in ln and ln.startswith("["))
    assert "checked=false" in line


def test_click_says_ticked_then_not_ticked():
    page2 = prompts_for(STEP1)[-1]
    b = box_id(page2)
    seen = prompts_for(STEP1 + [{"action": "click", "id": b}, {"action": "click", "id": b}])
    assert "it is now TICKED" in seen[-2]
    assert "it is now NOT ticked" in seen[-1]


def test_an_old_error_is_labelled_as_left_over():
    page2 = prompts_for(STEP1)[-1]
    b = box_id(page2)
    cont = next(int(ln[1:ln.index("]")]) for ln in page2.split("\n") if "Continue" in ln and ln.startswith("["))
    fill = {"action": "fill_many", "fields": [{"id": 1, "value": "2027-01-01"}, {"id": 2, "value": "85000"}]}
    choose = {"action": "select", "id": 0, "value": "Residential"}
    seen = prompts_for(STEP1 + [choose, fill, {"action": "click", "id": cont}, {"action": "click", "id": b}])
    after_continue, after_box = seen[-2], seen[-1]
    assert "PAGE ERROR: Error 55" in after_continue          # new error: shown as an error
    assert "still shown from before" in after_box             # same text after the box click: labelled as old
    assert "it is now TICKED" in after_box
