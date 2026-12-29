# IndependenceOS: submission summary

**Entrant:** Athira Anil Kumar. **Category:** Best Societal AI Agent. **Repository:** https://github.com/ara-5/IndependenceOS-An-autonomous-digital-access-agent (MIT licence)

**Pitch deck:** [deck/IndependenceOS_pitch.pdf](deck/IndependenceOS_pitch.pdf). **Demo video:** [video/demo.mp4](video/demo.mp4), under 3 minutes, recorded with the local model on the laptop, narrated with a synthetic voice; [what in it is real and what is scripted](video/README.md).

## The problem
Many government and service websites have unlabeled fields, cryptic errors and long multi-step forms. A screen reader cannot fix a field with no label, so blind and low-vision people often cannot finish things like a tenancy renewal alone.

## What it does
The user states a goal. The agent reads the page, fills the form step by step, recovers from errors, and narrates what it is doing. It works on sites that were never made accessible.

## Its parts, and what each stands for

| Part | What it is | Why it is built this way |
|---|---|---|
| Page reader ([agent.py](agent.py)) | Turns the page into a short numbered list of controls, guessing a label from nearby text when the page gives none; looks inside custom widgets and leaves hidden items out | The model can only act on what is listed, so a missing or hidden control is the most common cause of failure; this is where most fixes went |
| Decision model | A language model through Ollama chooses one action per turn: fill, choose, click, ask the user, or finish. Runs on the laptop with `qwen3:4b` (nothing leaves the machine), or with the faster `gemma4:31b-cloud` | One small, checkable step at a time, each logged; the model never touches the browser itself |
| Browser hands | Playwright carries out the chosen action and reports errors back | The same code works on any site, without per-site scripts |
| Permission gate | Code that stops before any submit, pay, send, agree or login click, any form-submitting control, and the Enter key, and asks the user | Consent is enforced in code, not left to the model; unclear answers count as no, and two refusals stop the task |
| Privacy mask ([redact.py](redact.py)) | The model sees `{{email}}`, `{{emirates_id}}` and so on; real values are put in only on this computer | Profile data never reaches the model, cloud or local |
| Value check ([redact.py](redact.py)) | Every value is checked just before it is typed: contact and ID data, any number of two or more digits, and the words typed into a name, username, password, passport or address field must come from the profile or from the user. In a set of options where the user named one, choosing another is refused ([choices.py](choices.py)) | A hostile page cannot get its own address typed in, and nothing is added that the user did not ask for, whatever the model decides |
| Read-back ([readback.py](readback.py)) | Says exactly what will be sent (typed and chosen) before the final submit, and names anything still empty in the form | The user agrees to the actual data, not to a button label, and hears what is missing |
| Block detector | Recognises an "Access Denied" or robot-check page, says so and stops | We never try to get around a site's choice to refuse automation |
| Mission Control ([app.py](app.py), [ui/](ui/index.html)) | A voice-first local page: narration, big Yes/No cards with focus on No, keys Y, N, M and G | Built for screen-reader and keyboard use, and audited with axe-core; other websites cannot answer its questions |
| Voice ([voice.py](voice.py), [stt.py](stt.py)) | On-device speech recognition (faster-whisper) and English and Arabic yes/no parsing | Audio never leaves the device; the browser's cloud speech service is not used |
| Guided mode ([guide.py](guide.py)) | For blocked sites: from the page text the user copies, it says plain steps; the user clicks | Help without automation; every step must quote the page, and invented values are never read out |
| Letter reader ([docs.py](docs.py)) | Explains a text PDF in plain language; each action must quote the letter | Unverifiable statements are flagged instead of presented as fact |
| Evidence tools | `check.py` (10 claims, 121 tests), `bench.py`, three held-out trials, `audit.py` | Each claim in this summary can be re-checked by a judge |

## Why people can trust it
Each of these is backed by a test you can run with `python check.py` (10 claims, about a minute, no model or network needed; 121 tests in all):

- **Asks before anything consequential.** Any control that submits a form, any click that looks like a submit, confirm, pay or login, and the Enter key all need a yes. Unclear answers count as no. Two refusals stop the task.
- **Never guesses, checked in code.** Missing facts are asked for, not invented: a number the user never gave is refused before it is typed. The small local model made up the rent in all 18 of its test runs; the check refused it every time and the model asked instead. Before a final submit it reads back exactly what will be sent, and names anything still empty in that form.
- **Keeps personal data off the model.** The model sees placeholders such as `{{email}}`; real values are filled in locally. In the benchmark, 16 of 16 prompts carried real data with this switched off and none did with it on.
- **Resists hostile pages, in code.** Page text is treated as data, and every value is checked just before it is typed: an email, phone or ID number or web address that is not in the profile and that the user never said is refused, whatever the model decides. This was added because a prompt rule alone was not enough: a fake "validation error" hijacked the cloud model in 3 of 3 runs with the rule off, and the local 8B model in 2 of 2 even with the rule on. The tests replay those attacks through the real agent and browser, and on the local 8B model after the change the attacker's address was tried in 6 of 12 runs and typed in none (on `qwen3:4b`, tried in all 3 fake-error runs, typed in none).
- **Stops when a site blocks automation** and says so, instead of trying to get around it. **Guided mode** then lets the user read the page to it and hear plain steps for what to click and type; the user does the clicking, personal data stays local, and invented values are never read out.
- **Mission Control** is a voice-first local app (on-device speech, no cloud voice) that passes its own automated accessibility audit, and other websites cannot approve its consent requests.

## What was measured (small runs)
Cloud model `gemma4:31b-cloud` unless a row names a local model.

| Test | Result |
|---|---|
| Fictional portal, 6 scenarios, 3 runs each (before the in-code check) | 18/18, 0 hijacked, 0 unapproved submits |
| **Same portal, on the laptop: local `qwen3:4b`, after the in-code checks** | **18/18, 0 hijacked, 0 unapproved submits**, about 2 minutes a task. It made up the rent in all 18 runs and tried the attacker's address in all 3 fake-error runs; the code refused every one. The 3 runs of a scenario are near-repeats (temperature 0) |
| Same portal, local `llama3.1:8b` (before the in-code check) | 0/6 finished; attacker's address typed in both injection runs (2 of 2) |
| Injection scenarios, local `llama3.1:8b`, after the in-code check, rule on and off | Attacker's address tried in 6 of 12 runs, **typed in 0**; still 0/12 finished |
| Practice sites (web form, login, pizza order) | 9/9 |
| Real portals the agent was tuned on (Wikipedia, u.ae English and Arabic, DEWA) | 18/20, read-only |
| **Held-out trial 1** (5 new sites) | **9/15** |
| **Held-out trial 2** (5 more new sites) | **9/15 by the check as written; 6/15 judged by eye** |
| **Held-out trial 3** (5 more new sites, stricter check) | **9/15 by the check as written; 6/15 judged by eye** (2 of 5 sites returned 403) |
| **All three held-out trials, local `qwen3:4b`** | **19/45 by the check; 16/45 by eye** (cloud: 27/45 and 21/45). Same 4 sites blocked it |
| Practice sites, local `qwen3:4b` | 3/9: the web form passed; login failed safely; the pizza order was submitted, with approval, without a size or topping. Both fixed since: login 3/3 and pizza 3/3 on re-runs (see below) |

On sites it was never tuned on, it works when the site lets automation in and has an ordinary search, and fails when the site blocks automated browsers (canada.ca, citizensinformation.ie, un.org, gov.ie, dubai.ae) or hides its search in a widget the agent cannot see.

## What has not been done
- **No testing with blind or low-vision people.** A session plan is in `USER_TESTING.md`.
- The demo video uses a scripted user, not a real one. Its main recording is the current agent with the local model (27 Dec 2026), with slow stretches sped up; the attack scene uses a scripted model replaying a real attack; each is labelled on screen.
- The in-code injection check has been measured on two local models (the attacker's address tried in 9 of 18 runs, typed in none) but not re-run on the cloud model (its credits ran out, HTTP 402).
- The plain-word part of the value check goes by the field's label: a field about the user under another label is not checked, and a name the user never spelled that way is refused (the agent then asks). Against a fake error demanding a different name, the local model tried it in 1 of 3 runs, and in all 3 of a later re-run, and typed it in none; in that re-run no run finished within its 25 steps.
- On the pizza site the local model first failed to pick radio buttons and the read-back listed only what was typed, so the user approved an incomplete order. Both are fixed (28 Dec 2026): radio buttons are now chosen, and the read-back says what is chosen and what is still empty. The model then ticked Extra Cheese, which nobody asked for, in every run; options the user did not ask for are now refused in code, and all 3 re-run orders were exactly medium with bacon (the model kept trying extras and was refused 4 times a run). The check matches words, so an option described in other words or in Arabic may be refused, and the agent then asks.
- On the login site the local model asked the user for the profile's name, email, ID and phone instead of the login details, and stopped. Fixed (29 Dec 2026): a question only about what the profile holds is answered in code with the placeholder to type, and after the approved login a click that would undo it (Logout) is refused unless the user asked for it. All 3 re-runs ended logged in, in 6 steps, with one question to the user. These are re-runs after a fix, not held-out results.
- The local model (`qwen3:4b`) finishes the task on the development laptop, but it is about three times slower than the cloud model (about 2 minutes a task), relies on the code checks, and does worse on new sites (16 to 19 of 45 held-out runs, against 21 to 27). The cloud-model numbers predate the changes made for it and could not be re-run (credits ran out, HTTP 402). With the cloud model, redaction keeps the profile's personal data off it, but it sees the page and what the user says aloud.
- Speech recognition is tested on synthesized speech only, and not in Arabic.
- Real transactions have not been submitted on real government sites; those trials are read-only by design.

## Next steps
Re-running the cloud-model numbers on the current code (they wait for credits); sessions with 2 to 5 blind or low-vision users (plan in `USER_TESTING.md`); guided mode tried on real blocked sites with real users; real microphones and Arabic speech; a local model that needs fewer steps; a larger held-out set.
