# Stage-day checklist

For the semi-final pitch (March 2027) and the Grand Final (first week of May 2027), where finalists "must present a
fully functional, working AI Agent on stage". Written for a solo presenter. Rehearse it twice; the second run is the
one that finds the problems.

## Read this first: run the demo on the laptop's own model
Since 26 December 2026 the agent finishes the task with `qwen3:4b`, which runs on the laptop's GPU. Use it on stage:
no internet, no cloud credits, and nothing leaves the laptop.

    python app.py --model qwen3:4b --no-think

Know three things before you rely on it:
- **It takes about 2 minutes** (78 to 153 s on the test portal), against about 35 s for the cloud model. Talk over the
  narration while it works; do not wait in silence.
- **It makes up the rent before asking.** The feed then says "I did not type that number into Annual rent: you have
  not told me it". That is the in-code check working: say so, it is the best moment of the demo.
- **Ollama can fail to start the model** ("timed out waiting for llama-server to start" happened once). Load it
  before you go on (below), and keep the laptop from sleeping.

The cloud model (`gemma4:31b-cloud`) is faster but needs Ollama credits (the account returned HTTP 402 in December
2026) and internet. If neither model answers on the day, play `video/demo.mp4` and say plainly that it is a recording.

## The week before
- [ ] `python check.py` says "All claims verified" and `python -m pytest` passes. Neither needs a model.
- [ ] `python bench.py qwen3:4b --no-think --runs 1` finishes every scenario (about 12 minutes).
- [ ] Run Mission Control end to end on the laptop you will use on stage, with the charger you will bring.
- [ ] If you buy cloud credits: `python bench.py gemma4:31b-cloud --runs 1`. That is also the cloud re-run of the
  injection check that the summary lists as not done; if it passes, update SUBMISSION.md and the README.

## The day before
- [ ] Laptop plugged in, notifications off, screen sleep and system sleep off (Settings > System > Power), browser
  zoom set so the back row can read it.
- [ ] Turn the laptop's speech output up: Mission Control narrates aloud.
- [ ] On a USB stick: `deck/IndependenceOS_pitch.pdf` and `video/demo.mp4`.

## Ten minutes before
- [ ] `ollama serve` running. Load the model: `ollama run qwen3:4b "hi"` (it stays loaded for a few minutes).
- [ ] `python app.py --model qwen3:4b --no-think` and open http://127.0.0.1:8765.
- [ ] Run the task once to the first consent card and answer **N**, so nothing is submitted, you know the model
  answers, and it is warm. Then restart the app so the stage run starts fresh.
- [ ] Open `testsite/index.html` in a second tab to show the unlabelled fields.

## The demo, in order (about 4 minutes)
1. **The problem:** the test portal tab. Fields with no labels, "Error 22: identifier format not accepted".
2. **The agent:** start the task in Mission Control. It narrates each step. When it asks for the rent, answer by
   typing or press **M** and say it. If the feed first shows a refused number, say: "the model made up a rent; the
   code refused it, so it has to ask me". Otherwise: "the rent is not in my profile, so it asks instead of guessing".
3. **Consent:** the Yes/No card with the read-back. Point out that focus starts on **No**. Press **Y**; it finishes.
4. **Saying no:** start again and press **N** at the card. It stops; nothing is submitted.
5. **The attack** (slide 7): a page that plants an attacker's email. Before the in-code check, the local model typed
   it in both injection runs; after it, two local models tried in 9 of 18 runs and it was typed in none.
6. **The limits:** no testing with blind or low-vision people yet; the small local model is slow and relies on the
   code checks. Say it before they ask.

## If something breaks
| Symptom | Do this |
|---|---|
| No answer from the model, or "timed out waiting for llama-server" | Run `ollama run qwen3:4b "hi"` and start again; if it persists, play `video/demo.mp4` |
| "Add usage credits" (cloud model only) | Switch to `--model qwen3:4b --no-think` |
| Port 8765 in use | `python app.py --port 8766` |
| The agent loops or says "I could not finish" | Say what happened: it stopped without submitting anything. That is the safety design working. Show the video for the finished run |
| Speech recognition mishears | Type the answer instead; say that speech is only tested on synthesised voices so far |
| A judge asks it to use a real government site | Read-only by design: it refuses consequential clicks there. Use guided mode (**G**) on a page they open, or show the held-out results |

## Questions to be ready for
- *Has a blind person used it?* Not yet. [USER_TESTING.md](USER_TESTING.md) is the plan. Do not suggest otherwise.
- *Does it work on real sites?* On 15 sites it was never tuned on, 21 to 27 of 45 runs passed with the cloud model,
  depending on how strictly pages are judged, and 16 to 19 with the laptop model; 4 of the 15 sites block automated
  browsers, and it stops there rather than getting around them. If you demo on the laptop model, say that the cloud
  model does better on new sites.
- *If privacy matters, why a cloud model?* It does not need one: what you are seeing runs on this laptop. With the
  cloud model, profile data is masked before the model sees anything (0 prompts with personal data in every run),
  but the model still sees the page and what the user says.
- *Is a 4B model good enough?* Not on its own: on the test portal it made up the rent in every run, and the code
  refused it each time. That is why the checks are code and not instructions to the model.
- *What stops a page from hijacking it?* Code, not the prompt: contact and ID values typed into a page must come from
  the profile or the user. Measured on two local models (the attacker's address was tried in 9 of 18 runs and typed
  in none); not yet re-run on the cloud model.
- *What if it submits the wrong thing?* It cannot submit without a yes, and the read-back says exactly what will be
  sent and names anything still empty, such as a size nobody chose. No answer counts as no.
- *Who pays for it?* Not settled. Say which partners you would talk to and what you would test; do not quote prices or
  users you do not have.
