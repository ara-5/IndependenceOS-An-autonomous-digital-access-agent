"""Before a final submit the read-back names what is still empty in the form, read from the page in code.

Found on the practice pizza order (httpbin.org/forms/post): a local model failed to pick a size or a topping, then
asked to submit. The read-back listed only what had been typed, so the user approved an order with no pizza in it.
"""
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

import agent

ORDER_FORM = (Path(__file__).parent / "testsite" / "order_form.html").resolve().as_uri()


def gaps(html, button="#go"):
    """Run UNFILLED_JS for the control `button` on a page made of `html`; return the labels it reports."""
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        page.set_content(html)
        page.locator(button).evaluate("e => e.setAttribute('data-aid', '7')")
        out = agent.unfilled(page, 7)
        browser.close()
    return [(g["label"], g["required"]) for g in out]


def test_empty_fields_unchosen_radios_and_ticked_nothing_are_named():
    html = """<form>
      <p><label>Customer name: <input value="Amira"></label></p>
      <p><label>Telephone: <input type=tel required></label></p>
      <fieldset><legend> Pizza Size </legend>
        <label><input type=radio name=size> Small</label><label><input type=radio name=size> Large</label></fieldset>
      <fieldset><legend>Toppings</legend>
        <label><input type=checkbox name=t> Bacon</label><label><input type=checkbox name=t> Onion</label></fieldset>
      <label>Size of bag <select><option>-- choose --</option><option>S</option></select></label>
      <label>Notes <textarea></textarea></label>
      <button id=go>Submit order</button></form>"""
    assert gaps(html) == [("Telephone", True), ("Pizza Size", False), ("Toppings", False),
                          ("Size of bag", False), ("Notes", False)]  # in page order


def test_filled_and_chosen_items_are_not_named():
    html = """<form>
      <label>Name <input value="Amira"></label>
      <fieldset><legend>Size</legend><label><input type=radio name=s checked> M</label>
        <label><input type=radio name=s> L</label></fieldset>
      <fieldset><legend>Toppings</legend><label><input type=checkbox name=t checked> Bacon</label>
        <label><input type=checkbox name=t> Onion</label></fieldset>
      <label>Type <select><option value="">Select…</option><option selected>Residential</option></select></label>
      <button id=go>Submit</button></form>"""
    assert gaps(html) == []


def test_only_the_form_being_sent_is_read():
    html = """<form role=search><input name=q placeholder="Search"><button>Go</button></form>
      <form><label>Email <input type=email value="a@b.c"></label><button id=go>Send</button></form>
      <form><label>Other form <input></label></form>"""
    assert gaps(html) == []


def test_without_a_form_menus_search_and_hidden_steps_are_left_out():
    html = """<header><input placeholder="Search the site"></header>
      <input type=search aria-label="Find">
      <div style="display:none"><label>Old step <input></label></div>
      <div><span>Annual rent</span><input></div>
      <div class=box></div><span>I agree to the terms</span>
      <div class=box></div><span>Send me offers</span>
      <div id=go onclick="">Confirm and submit</div>"""
    assert gaps(html) == [("Annual rent", False), ("I agree to the terms", False)]


def test_an_optional_single_box_is_a_choice_not_a_gap():
    html = """<form><label><input type=checkbox name=news> Email me offers</label>
      <label><input type=checkbox name=ok required> I have read the notice</label>
      <label><input type=checkbox name=t> I accept the terms</label><button id=go>Register</button></form>"""
    assert gaps(html) == [("I have read the notice", True), ("I accept the terms", False)]


def test_the_pizza_order_read_back_names_the_missing_size_and_toppings():
    """End to end with a scripted model: it types the contact details, skips size and toppings, then submits."""
    actions = [{"action": "fill_many", "fields": [{"id": 0, "value": "{{full_name}}"}, {"id": 1, "value": "{{mobile}}"},
                                                  {"id": 2, "value": "{{email}}"}]},
               {"action": "click", "id": 12}]  # "Submit order"
    script, asked, seen = iter(actions), [], []
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        m = agent.run_task("m", lambda q: asked.append(q) or False, lambda q: "", url=ORDER_FORM,
                           goal="Order a medium pizza with bacon.", max_steps=4, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    assert '[12] clickable label="Submit order"' in seen[1]  # the id the script clicks is the submit button
    assert len(asked) == 1
    q = asked[0]
    assert q.startswith("This will send: Customer name: ")
    assert ("Not filled in: Pizza Size, Pizza Toppings, Preferred delivery time, Delivery instructions. "
            'Click "Submit order"?') in q
    assert agent.PROFILE["full_name"] in q  # the user hears the real name ...
    assert agent.PROFILE["full_name"] not in "".join(seen)  # ... the model never sees it
    assert any(e["event"] == "unfilled" and "Pizza Size" in e["items"] for e in m["audit"])
    # after a "no", the model is told what the user was told is missing (labels only), so it can fix it
    assert "the user was told these are not filled in: Pizza Size, Pizza Toppings" in seen[-1]


def test_a_group_with_no_heading_is_named_by_its_options_and_the_clicked_group_is_not_a_gap():
    html = """<form><label><input type=radio name=p> Pay now</label><label><input type=radio name=p> Pay later</label>
      <label><input type=radio name=d> Pick up</label><label><input type=radio name=d> Delivery</label>
      <button id=go>Order</button></form>"""
    assert gaps(html) == [("Pay now / Pay later", False), ("Pick up / Delivery", False)]
    # the action is the "Pay now" radio itself: its own group is being filled, so only the other group is named
    assert gaps(html, button="input[name=p] >> nth=0") == [("Pick up / Delivery", False)]


def test_a_group_with_a_plain_text_heading_uses_it():
    html = """<form><p>Delivery slot:</p><label><input type=radio name=s> Morning</label>
      <label><input type=radio name=s> Evening</label><button id=go>Book</button></form>"""
    assert gaps(html) == [("Delivery slot", False)]
