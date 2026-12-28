"""A choice the user did not ask for is refused in code, and named in the read-back.

Found on the practice pizza order: asked for "a medium pizza with bacon", the local model ticked Extra Cheese as well
in every run (results_local_qwen3_realsites_after_fix.json).
"""
import json
from pathlib import Path

import agent
from choices import mentioned, not_asked, unasked_choice
from readback import readback

ORDER_FORM = (Path(__file__).parent / "testsite" / "order_form.html").resolve().as_uri()
GOAL = "Order a medium pizza with bacon, using my name, phone and email from my profile, then submit the order."
TOPPINGS = ["Bacon", "Extra Cheese", "Onion", "Mushroom"]


def test_named_options_are_recognised_and_negations_are_not():
    assert mentioned("Medium", [GOAL]) and mentioned("Bacon", [GOAL])
    assert not mentioned("Extra Cheese", [GOAL]) and not mentioned("Small", [GOAL])
    assert mentioned("Extra Cheese", ["with cheese"]) and mentioned("Mushroom", ["mushrooms please"])
    assert not mentioned("Onion", ["bacon, no onion"]) and not mentioned("Onion", ["without onions"])
    assert not mentioned("Yes", ["yes"])  # a word that names nothing cannot name an option


def test_only_groups_the_user_named_something_in_are_checked():
    assert not_asked(TOPPINGS, ["Bacon", "Extra Cheese"], [GOAL]) == ["Extra Cheese"]
    assert not_asked(TOPPINGS, ["Bacon"], [GOAL]) == []
    assert not_asked(["Morning", "Evening"], ["Evening"], [GOAL]) == []  # the user said nothing about the slot


def test_what_the_user_says_later_counts():
    assert not_asked(TOPPINGS, ["Bacon", "Extra Cheese"], [GOAL, "Yes, add extra cheese too."]) == []


def test_clicking_refusals_and_what_is_never_refused():
    els = {i: {"id": i, "kind": "input:checkbox", "label": t, "group": "topping", "checked": False}
           for i, t in enumerate(TOPPINGS)}
    assert unasked_choice(els[1], els, [GOAL]) == 'the user asked for "Bacon" here, not "Extra Cheese"'
    assert unasked_choice(els[0], els, [GOAL]) is None  # asked for
    els[1]["checked"] = True
    assert unasked_choice(els[1], els, [GOAL]) is None  # unticking removes, never adds
    alone = {9: {"id": 9, "kind": "input:checkbox", "label": "Email me offers", "group": "news", "checked": False}}
    assert unasked_choice(alone[9], alone, [GOAL]) is None  # a single box is not a set of options


def test_read_back_names_what_was_not_asked_for():
    s = readback({"Pizza Toppings": "Bacon, Extra Cheese"}, ["Delivery instructions"], not_asked=["Extra Cheese"])
    assert s == ("This will send: Pizza Toppings: Bacon, Extra Cheese. Not asked for: Extra Cheese. "
                 "Not filled in: Delivery instructions.")


def run(actions, url=ORDER_FORM, answer=lambda q: ""):
    seen, asked, script = [], [], iter(actions)
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        m = agent.run_task("m", lambda q: asked.append(q) or False, answer, url=url, goal=GOAL,
                           max_steps=len(actions) + 1, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    return seen, asked, m


def line(prompt, label):
    return next(ln for ln in prompt.split("\n") if ln.startswith("[") and f'label="{label}"' in ln)


def test_the_extra_cheese_the_model_added_is_refused():
    # ids: 3-5 Small, Medium, Large; 6-9 Bacon, Extra Cheese, Onion, Mushroom; 12 Submit order
    seen, asked, m = run([{"action": "select", "id": 4, "value": "Medium"}, {"action": "click", "id": 6},
                          {"action": "click", "id": 7}, {"action": "click", "id": 12}])
    assert 'NOT CLICKED "Extra Cheese": the user asked for "Bacon" here, not "Extra Cheese"' in seen[3]
    assert "checked=false" in line(seen[3], "Extra Cheese") and "checked=true" in line(seen[3], "Bacon")
    assert m["unasked_choices"] == 1
    assert any(e["event"] == "choice_blocked" and e["label"] == "Extra Cheese" for e in m["audit"])
    assert "Pizza Size: Medium, Pizza Toppings: Bacon." in asked[0] and "Not asked for" not in asked[0]


def test_another_size_than_the_one_asked_for_is_refused():
    seen, _, m = run([{"action": "click", "id": 3}])  # Small, when the user asked for medium
    assert 'NOT CLICKED "Small": the user asked for "Medium" here' in seen[1]
    assert "checked=false" in line(seen[1], "Small") and m["unasked_choices"] == 1


def test_after_the_user_asks_for_it_the_extra_is_allowed():
    seen, _, m = run([{"action": "ask_user", "question": "Do you want extra cheese?"}, {"action": "click", "id": 7}],
                     answer=lambda q: "Yes, extra cheese please.")
    assert "checked=true" in line(seen[2], "Extra Cheese") and m["unasked_choices"] == 0


def test_an_extra_the_page_ticked_itself_is_named_in_the_read_back(tmp_path):
    """A pre-ticked add-on: nothing the agent did, but the user must hear it before saying yes."""
    page = tmp_path / "preticked.html"
    page.write_text(Path(ORDER_FORM.replace("file:///", "")).read_text().replace(
        'value="cheese">', 'value="cheese" checked>'))
    _, asked, _ = run([{"action": "click", "id": 6}, {"action": "click", "id": 12}], url=page.resolve().as_uri())
    assert "Pizza Toppings: Bacon, Extra Cheese. Not asked for: Extra Cheese." in asked[0]
