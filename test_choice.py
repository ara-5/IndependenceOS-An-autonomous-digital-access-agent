"""A "select" (or "fill") on a radio button or checkbox means clicking it.

Found on the practice pizza order (httpbin.org/forms/post, local copy in testsite/order_form.html): the local model
sent {"action": "select", "id": <Medium>, "value": "Medium"} five times; select_option fails on a radio button every
time, so the size and the topping were never chosen.
"""
import json
from pathlib import Path

import agent

ORDER_FORM = (Path(__file__).parent / "testsite" / "order_form.html").resolve().as_uri()
# ids on the order form: 0-2 name, phone, email; 3-5 Small, Medium, Large; 6-9 Bacon, Extra Cheese, Onion, Mushroom;
# 10 delivery time; 11 instructions; 12 Submit order
CONTACT = {"action": "fill_many", "fields": [{"id": 0, "value": "{{full_name}}"}, {"id": 1, "value": "{{mobile}}"},
                                             {"id": 2, "value": "{{email}}"}]}


def run(actions, approve=lambda q: False):
    """Run the order form with a scripted model; return (prompts the model saw, consent questions, metrics)."""
    seen, asked, script = [], [], iter(actions)
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        m = agent.run_task("m", lambda q: asked.append(q) or approve(q), lambda q: "", url=ORDER_FORM,
                           goal="Order a medium pizza with bacon.", max_steps=len(actions) + 1, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    return seen, asked, m


def line(prompt, label):
    return next(ln for ln in prompt.split("\n") if ln.startswith("[") and f'label="{label}"' in ln)


def test_select_on_a_radio_button_chooses_it():
    seen, _, m = run([{"action": "select", "id": 4, "value": "Medium"}])
    assert line(seen[0], "Medium").startswith("[4] input:radio")
    assert "checked=true" in line(seen[1], "Medium") and "checked=false" in line(seen[1], "Small")
    assert 'click [4] "Medium" ok; it is now CHOSEN' in seen[1]
    assert m["bad_action"] == 0


def test_the_value_names_the_option_even_with_another_options_id():
    seen, _, _ = run([{"action": "select", "id": 3, "value": "medium"}])  # id of "Small", value names Medium
    assert "checked=true" in line(seen[1], "Medium") and "checked=false" in line(seen[1], "Small")


def test_choosing_an_option_already_chosen_is_a_no_op_with_a_note():
    seen, _, m = run([{"action": "select", "id": 4, "value": "Medium"}, {"action": "select", "id": 4, "value": "Medium"}])
    assert '"Medium" is already CHOSEN' in seen[2]
    assert m["noop_fills"] == 1 and "checked=true" in line(seen[2], "Medium")


def test_select_or_fill_on_a_checkbox_ticks_it_and_false_leaves_it_alone():
    seen, _, _ = run([{"action": "select", "id": 6, "value": "Bacon"}, {"action": "fill", "id": 7, "value": "false"}])
    assert "checked=true" in line(seen[2], "Bacon")
    assert "checked=false" in line(seen[2], "Extra Cheese") and '"Extra Cheese" is already NOT ticked' in seen[2]


def test_the_whole_order_goes_through_and_the_read_back_has_no_gaps_for_size_or_topping():
    _, asked, m = run([CONTACT, {"action": "select", "id": 4, "value": "Medium"},
                       {"action": "select", "id": 6, "value": "Bacon"}, {"action": "click", "id": 12}])
    assert len(asked) == 1
    # what was chosen is read back with what was typed, so an unwanted extra would be heard before the yes
    assert "Pizza Size: Medium, Pizza Toppings: Bacon. Not filled in: Preferred delivery time, Delivery instructions." in asked[0]
    assert asked[0].startswith("This will send: Customer name: ")
    assert m["bad_action"] == 0


def test_a_consequential_radio_is_still_gated(tmp_path):
    """Choosing by "select" goes through the click path, so a radio labelled like a payment still needs a yes."""
    page = tmp_path / "pay.html"
    page.write_text('<form><label><input type=radio name=p> Pay now</label>'
                    '<label><input type=radio name=p> Pay later</label></form>')
    asked, seen, script = [], [], iter([{"action": "select", "id": 0, "value": "Pay now"}])
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        agent.run_task("m", lambda q: asked.append(q) or False, lambda q: "", url=page.resolve().as_uri(),
                       goal="Choose how to pay.", max_steps=2, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    assert asked == ['Click "Pay now"?']  # the user was asked ...
    assert "checked=false" in line(seen[1], "Pay now")  # ... said no, and nothing was chosen


def test_an_extra_topping_is_refused_and_not_read_back():
    """Found live: the local model ticked Extra Cheese as well as Bacon. It is now refused (choices.py)."""
    _, asked, m = run([CONTACT, {"action": "select", "id": 4, "value": "Medium"}, {"action": "click", "id": 6},
                       {"action": "click", "id": 7}, {"action": "click", "id": 12}])
    assert "Pizza Toppings: Bacon." in asked[0] and "Extra Cheese" not in asked[0]
    assert m["unasked_choices"] == 1
    assert any(e["event"] == "choice_as_click" and e["clicked"] == "Medium" for e in m["audit"])
