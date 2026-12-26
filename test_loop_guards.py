"""Guards against the loops small local models fall into on a form: choosing a dropdown value it already shows,
and typing a garbled date. Each gets a plain reason instead of a wasted step or a misleading one."""
from test_checkbox_state import STEP1, prompts_for


def last(p):  # the newest line of RECENT ACTIONS
    return [ln for ln in p.split("RECENT ACTIONS:")[1].split("Next action")[0].split("\n") if ln.strip()][-1]


def test_choosing_the_shown_value_again_is_not_progress():
    choose = {"action": "select", "id": 0, "value": "Residential"}
    seen = prompts_for(STEP1 + [choose, choose])
    assert last(seen[-2]).startswith('select [0] "Contract type" ok')
    assert "already shows" in last(seen[-1]) and "Do NOT choose it again" in last(seen[-1])


def test_a_garbled_date_gets_a_format_reason_not_an_ask_the_user_reason():
    seen = prompts_for(STEP1 + [{"action": "fill", "id": 1, "value": "2027-01-0:00"}])
    assert "YYYY-MM-DD" in last(seen[-1]) and "ask_user" not in last(seen[-1])


def test_a_proper_date_from_the_profile_is_typed():
    seen = prompts_for(STEP1 + [{"action": "fill", "id": 1, "value": "2027-01-01"}])
    assert last(seen[-1]).startswith('fill [1] "New start date" ok')


def test_the_repeat_hint_no_longer_suggests_enter_on_a_form():
    fill = {"action": "fill", "id": 1, "value": "2027-01-01"}
    seen = prompts_for(STEP1 + [fill, fill])
    assert "press Enter only in a search box" in last(seen[-1])


def test_the_same_error_after_continue_is_reported_again():
    """Continue clicked twice without ticking the box: the page's answer to each click is shown, not hidden as old."""
    page2 = prompts_for(STEP1)[-1]
    cont = next(int(ln[1:ln.index("]")]) for ln in page2.split("\n") if "Continue" in ln and ln.startswith("["))
    seen = prompts_for(STEP1 + [{"action": "click", "id": cont}, {"action": "click", "id": cont}])
    assert "PAGE ERROR: Error 31" in last(seen[-2]) and "PAGE ERROR: Error 31" in last(seen[-1])


def test_fill_on_a_dropdown_chooses_the_option():
    seen = prompts_for(STEP1 + [{"action": "fill", "id": 0, "value": "Residential"}])
    assert last(seen[-1]).startswith('select [0] "Contract type" ok')
