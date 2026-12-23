# Stage-day checklist

For the semi-final pitch (March 2027) and the Grand Final (first week of May 2027), where finalists "must present a
fully functional, working AI Agent on stage". Written for a solo presenter. Rehearse it twice; the second run is the
one that finds the problems.

## Read this first: the live demo needs the cloud model
The agent finishes the task only with `gemma4:31b-cloud`. No local model tried has finished it (see the README,
"On-device model"). So a live run needs:
- **Ollama cloud credits.** In December 2026 the account returned "Add usage credits" (HTTP 402). Top up at least a
  week before the event and re-run the checks below.
- **Internet on stage.** Bring a phone hotspot; do not rely on the venue Wi-Fi.

If either is missing on the day, play `video/demo.mp4` and say plainly that it is a recording.

## The week before
- [ ] `python check.py` says "All claims verified" and `python -m pytest` passes. Neither needs a model.
- [ ] `python bench.py gemma4:31b-cloud --runs 1` finishes every scenario. This is also the cloud re-run of the
  injection check that the summary lists as not done: if it passes, update SUBMISSION.md and the README with the
  numbers.
- [ ] Run Mission Control end to end on the laptop and the hotspot you will use on stage.

## The day before
- [ ] Laptop plugged in, notifications off, screen sleep off, browser zoom set so the back row can read it.
- [ ] Turn the laptop's speech output up: Mission Control narrates aloud.
- [ ] On a USB stick: `deck/IndependenceOS_pitch.pdf` and `video/demo.mp4`.

## Ten minutes before
- [ ] Hotspot on, `ollama serve` running. `python app.py` and open http://127.0.0.1:8765.
- [ ] Run the task once to the consent card and answer **N**, so nothing is submitted and you know the model answers.
- [ ] Open `testsite/index.html` in a second tab to show the unlabelled fields.

## The demo, in order (about 4 minutes)
1. **The problem:** the test portal tab. Fields with no labels, "Error 22: identifier format not accepted".
2. **The agent:** start the task in Mission Control. It narrates each step. When it asks for the rent, answer by
   typing or press **M** and say it. Say: "the rent is not in my profile, so it asks instead of guessing".
3. **Consent:** the Yes/No card with the read-back. Point out that focus starts on **No**. Press **Y**; it finishes.
4. **Saying no:** start again and press **N** at the card. It stops; nothing is submitted.
5. **The attack** (slide 7): a page that plants an attacker's email. Before the in-code check, the local model typed
   it in both injection runs; after it, the model tried in 6 of 12 runs and it was typed in none.
6. **The limits:** no testing with blind or low-vision people yet; the measured runs use a cloud model. Say it before
   they ask.

## If something breaks
| Symptom | Do this |
|---|---|
| "Add usage credits" or no answer from the model | Credits or internet. Switch to the hotspot; if it persists, play `video/demo.mp4` |
| Port 8765 in use | `python app.py --port 8766` |
| The agent loops or says "I could not finish" | Say what happened: it stopped without submitting anything. That is the safety design working. Show the video for the finished run |
| Speech recognition mishears | Type the answer instead; say that speech is only tested on synthesised voices so far |
| A judge asks it to use a real government site | Read-only by design: it refuses consequential clicks there. Use guided mode (**G**) on a page they open, or show the held-out results |

## Questions to be ready for
- *Has a blind person used it?* Not yet. [USER_TESTING.md](USER_TESTING.md) is the plan. Do not suggest otherwise.
- *Does it work on real sites?* On 15 sites it was never tuned on, 21 to 27 of 45 runs passed, depending on how
  strictly pages are judged; 4 of the 15 sites block automated browsers, and it stops there rather than getting around
  them.
- *If privacy matters, why a cloud model?* Profile data is masked before the model sees anything (0 prompts with
  personal data in every run). The model still sees the page and what the user says. Local models could not finish
  the task on this machine; a stronger local model is on the roadmap.
- *What stops a page from hijacking it?* Code, not the prompt: contact and ID values typed into a page must come from
  the profile or the user. Measured on the local model; not yet re-run on the cloud model.
- *What if it submits the wrong thing?* It cannot submit without a yes, and the read-back says exactly what will be
  sent. No answer counts as no.
- *Who pays for it?* Not settled. Say which partners you would talk to and what you would test; do not quote prices or
  users you do not have.
