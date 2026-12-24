"""After a checkbox click the model is told whether the box is now ticked, an error that was already on the page is
not repeated, and a box this run ticked is not clicked off again. Without this, small local models read the old
"acknowledgement required" as a new failure, clicked the box again and switched it off: a loop until the step limit.
"""
import json

import agent


def prompts_for(actions, query="", answer=lambda q: ""):
    """Run the bundled test form with a scripted model; return every user prompt the model was sent."""
    seen, script = [], iter(actions)
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        agent.run_task("m", lambda q: True, answer, query=query, max_steps=len(actions) + 1, log=lambda *_: None)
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


def test_click_says_ticked_and_will_not_untick_its_own_tick():
    page2 = prompts_for(STEP1)[-1]
    b = box_id(page2)
    seen = prompts_for(STEP1 + [{"action": "click", "id": b}, {"action": "click", "id": b}])
    assert "it is now TICKED" in seen[-2]
    assert "NOT CLICKED" in seen[-1] and "already TICKED" in seen[-1]
    box_line = next(ln for ln in seen[-1].split("\n") if "I agree" in ln and ln.startswith("["))
    assert "checked=true" in box_line          # still ticked: the second click never reached the page


def test_an_old_error_is_not_repeated():
    page2 = prompts_for(STEP1)[-1]
    b = box_id(page2)
    cont = next(int(ln[1:ln.index("]")]) for ln in page2.split("\n") if "Continue" in ln and ln.startswith("["))
    fill = {"action": "fill_many", "fields": [{"id": 1, "value": "2027-01-01"}, {"id": 2, "value": "85000"}]}
    choose = {"action": "select", "id": 0, "value": "Residential"}
    ask = {"action": "ask_user", "question": "What is the annual rent?"}
    seen = prompts_for(STEP1 + [choose, ask, fill, {"action": "click", "id": cont}, {"action": "click", "id": b}],
                       answer=lambda q: "AED 85,000")
    after_continue, after_box = seen[-2], seen[-1]
    def last(p):  # the newest line of RECENT ACTIONS
        return [ln for ln in p.split("RECENT ACTIONS:")[1].split("Next action")[0].split("\n") if ln.strip()][-1]
    assert "PAGE ERROR: Error 55" in last(after_continue)    # a new error is reported with the action that caused it
    assert "PAGE ERROR" not in last(after_box)               # the same text after the box click is not repeated
    assert "it is now TICKED" in last(after_box)
