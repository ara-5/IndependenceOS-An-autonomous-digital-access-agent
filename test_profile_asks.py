"""A question of fact about what is already in the profile is answered in code, not put to the user.

Found on the login practice site (the-internet.herokuapp.com/login): the local model asked "What is your full name?
Your email address? Your Emirates ID? Your mobile number?" three times, holding all four as placeholders, and the run
stopped as stuck without ever asking for the login details the goal said to ask for.
"""
import json

import agent
from agent import PROFILE, profile_asks

LOGIN_ASK = "What is your full name? Your email address? Your Emirates ID? Your mobile number?"


def test_a_question_made_only_of_profile_fields_is_recognised():
    assert profile_asks(LOGIN_ASK, PROFILE) == ["full_name", "email", "emirates_id", "mobile"]
    assert profile_asks("What is your phone number?", PROFILE) == ["mobile"]
    assert profile_asks("Please tell me the new start date.", PROFILE) == ["new_start_date"]
    # exactly as the local model wrote it on the login site: the profile's own key, once with a stray colon
    live = "What is your full name? Your email address? Your emirates_id? Your mobile number?"
    assert profile_asks(live, PROFILE) == ["full_name", "email", "emirates_id", "mobile"]
    assert profile_asks(live.replace("emirates_id", "em:irates_id"), PROFILE) == ["full_name", "email", "emirates_id", "mobile"]


def test_a_question_that_asks_for_anything_else_goes_to_the_user():
    for q in ("What are your username and password?", "What is your name and password?",
              "What is your annual rent?", "Your username?", "What is your user name?",
              "Do you want to continue?", ""):
        assert profile_asks(q, PROFILE) == [], q


def test_a_field_the_profile_does_not_have_is_asked():
    assert profile_asks("What is your email?", {**PROFILE, "email": ""}) == []


def run(actions):
    seen, asked, script = [], [], iter(actions)
    real = agent.ask_llm

    def fake(model, msgs):
        seen.append(msgs[-1]["content"])
        return json.dumps(next(script, {"action": "done", "summary": "stop"}))

    agent.ask_llm = fake
    try:
        m = agent.run_task("m", lambda q: True, lambda q: asked.append(q) or "Use my profile.",
                           max_steps=len(actions) + 1, log=lambda *_: None)
    finally:
        agent.ask_llm = real
    return seen, asked, m


def test_a_question_of_fact_is_not_put_to_the_user():
    seen, asked, m = run([{"action": "ask_user", "question": LOGIN_ASK},
                          {"action": "ask_user", "question": "What is your annual rent?"}])
    assert asked == ["What is your annual rent?"]  # only what the profile cannot answer reached the user
    assert "NOT ASKED: {{full_name}}, {{email}}, {{emirates_id}}, {{mobile}} are already in USER PROFILE" in seen[1]
    assert m["profile_asks"] == 1 and m["asks"] == 1


def test_a_question_of_choice_reaches_the_user_once_with_a_note():
    q = "Which email should the portal use?"
    seen, asked, m = run([{"action": "ask_user", "question": q}, {"action": "ask_user", "question": q}])
    assert asked == [q]  # the user may want another address than the profile's; asking twice is nagging
    assert "(note: {{email}} is already in USER PROFILE: type the placeholder itself, unless the user gave" in seen[1]
    assert "NOT ASKED again: {{email}}" in seen[2]


def test_after_the_field_was_typed_the_question_reaches_the_user():
    """The page may have refused the profile's value: then asking is right."""
    _, asked, m = run([{"action": "fill", "id": 3, "value": "{{email}}"}, {"action": "ask_user", "question": "What is your email?"}])
    assert asked == ["What is your email?"]
    assert m["profile_asks"] == 0
