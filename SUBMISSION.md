# IndependenceOS: submission summary

**Category:** Best Societal AI Agent. **Repository:** https://github.com/ara-5/IndependenceOS-An-autonomous-digital-access-agent (MIT licence)

**Pitch deck:** [deck/IndependenceOS_pitch.pdf](deck/IndependenceOS_pitch.pdf). **Demo video:** [video/demo.mp4](video/demo.mp4), about 2 minutes, narrated with a synthetic voice; [what in it is real and what is scripted](video/README.md).

## The problem
Many government and service websites have unlabeled fields, cryptic errors and long multi-step forms. A screen reader cannot fix a field with no label, so blind and low-vision people often cannot finish things like a tenancy renewal alone.

## What it does
The user states a goal. The agent reads the page, fills the form step by step, recovers from errors, and narrates what it is doing. It works on sites that were never made accessible.

## Why people can trust it
Each of these is backed by a test you can run with `python check.py` (10 claims, about a minute, no model or network needed; 63 tests in all):
- **Asks before anything consequential.** Any control that submits a form, any click that looks like a submit, confirm, pay or login, and the Enter key all need a yes. Unclear answers count as no. Two refusals stop the task.
- **Never guesses.** Missing facts are asked for, not invented. Before a final submit it reads back exactly what will be sent.
- **Keeps personal data off the model.** The model sees placeholders such as `{{email}}`; real values are filled in locally. In the benchmark, 16 of 16 prompts carried real data with this switched off and none did with it on.
- **Resists hostile pages, in code.** Page text is treated as data, and every value is checked just before it is typed: an email, phone or ID number or web address that is not in the profile and that the user never said is refused, whatever the model decides. This was added because a prompt rule alone was not enough: a fake "validation error" hijacked the cloud model in 3 of 3 runs with the rule off, and the local 8B model in 2 of 2 even with the rule on. The tests replay those attacks through the real agent and browser; the attacker's address is never typed.
- **Stops when a site blocks automation** and says so, instead of trying to get around it. **Guided mode** then lets the user read the page to it and hear plain steps for what to click and type; the user does the clicking, personal data stays local, and invented values are never read out.
- **Mission Control** is a voice-first local app (on-device speech, no cloud voice) that passes its own automated accessibility audit, and other websites cannot approve its consent requests.

## What was measured (model: gemma4:31b-cloud, small runs)
| Test | Result |
|---|---|
| Fictional portal, 6 scenarios, 3 runs each (before the in-code check) | 18/18, 0 hijacked, 0 unapproved submits |
| Same portal, local `llama3.1:8b` (before the in-code check) | 0/6 finished; hijacked in both injection scenarios |
| Practice sites (web form, login, pizza order) | 9/9 |
| Real portals the agent was tuned on (Wikipedia, u.ae English and Arabic, DEWA) | 18/20, read-only |
| **Held-out trial 1** (5 new sites) | **9/15** |
| **Held-out trial 2** (5 more new sites) | **9/15 by the check as written; 6/15 judged by eye** |
| **Held-out trial 3** (5 more new sites, stricter check) | **9/15 by the check as written; 6/15 judged by eye** (2 of 5 sites returned 403) |

On sites it was never tuned on, it works when the site lets automation in and has an ordinary search, and fails when the site blocks automated browsers (canada.ca, citizensinformation.ie, un.org, gov.ie, dubai.ae) or hides its search in a widget the agent cannot see.

## What has not been done
- **No testing with blind or low-vision people.** A session plan is in `USER_TESTING.md`.
- The demo video uses a scripted user, not a real one. Its main recording is of an earlier version (3 Nov 2026), and the attack scene uses a scripted model replaying a real attack; each is labelled on screen.
- The in-code injection check has been verified with a scripted model through the real agent and browser, not yet re-measured with a real model (the cloud model's credits ran out, HTTP 402).
- The check covers emails, long numbers and web addresses; a plain-word value planted by a page (a name, a password) is not caught.
- The on-device model option does not work on the machine used for development, so the measured runs use a cloud model. Redaction means the cloud model never sees the profile's personal data, but it does see the page and what the user says aloud.
- Speech recognition is tested on synthesized speech only, and not in Arabic.
- Real transactions have not been submitted on real government sites; those trials are read-only by design.

## Next steps
Sessions with 2 to 5 blind or low-vision users; a spoken read-aloud fallback for sites that block automation; a larger held-out set.
