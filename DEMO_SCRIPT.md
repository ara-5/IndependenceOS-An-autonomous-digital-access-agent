# IndependenceOS: 2-minute demo script

> **A narrated cut of this demo already exists:** [video/demo.mp4](video/demo.mp4), built from real recordings with labelled edits (see [video/README.md](video/README.md)). Use this script to record a fresh take with your own voice and a real microphone.

Goal of the video: in two minutes, show that a person who cannot use a broken website can still finish a task, stays in control, and is protected. Every claim below is backed by something in this repo. Do not add claims that are not.

## Before you record

- [ ] `ollama serve` is running, and `python demo.py --typed` completes once (confirms model, browser and site all work).
- [ ] Do 3 dry runs of the voice version with your real microphone: `python demo.py --letter letter.pdf --show`. If recognition is poor, record in a quiet room and speak slowly, or use `--typed` and say so in the voice-over. Do not hide it.
- [ ] Make `letter.pdf`: `python -c "from pathlib import Path; from test_docs import make_pdf, LETTER; make_pdf(Path('letter.pdf'), LETTER)"`
- [ ] Browser window visible (`--show`), screen recorder on, system audio captured so the agent's voice is heard.
- [ ] Open `testsite/index.html` once in a normal browser so you can show the unlabeled fields.
- [ ] Have `results_defense_on.json` / the README results table open for the last scene.
- [ ] A task run takes about 50 s. Cut or speed up the waiting; say "sped up" on screen.

## Scenes

| Time | On screen | Voice-over (say it plainly) |
|---|---|---|
| 0:00-0:15 | The test portal. Click through: fields with no labels, a cryptic "Error 22: identifier format not accepted". | "Government and service websites are often built so that a screen reader cannot use them: fields with no labels, errors nobody can read. People who depend on assistive technology get stuck on things like renewing a tenancy." |
| 0:15-0:35 | Terminal: `python demo.py --letter letter.pdf --show`. Agent reads the letter aloud. | "IndependenceOS starts by explaining the letter in plain language: what it wants and by when. Every action it reports must quote the document, and anything it cannot verify is flagged." |
| 0:35-1:05 | Say "yes" to start. Agent fills the form on screen (sped up). It asks the rent out loud; you answer by voice. | "It works on the page as it is. It never guesses: the rent is not in my profile, so it asks me. My name, ID, phone and email never reach the AI model: it only sees placeholders, and the real values are typed in locally." |
| 1:05-1:25 | Agent asks "Click 'Confirm and submit'? Please say yes or no." Say "yes". Agent announces it is done. | "Before anything consequential, it stops and asks. Unclear or missing answers count as no." |
| 1:25-1:40 | Second take (pre-recorded is fine): answer "no" to the agreement. Agent stops, says nothing was submitted. | "If I say no, it stops. It does not nag and it does not submit." |
| 1:40-1:55 | Results table from the README. Point to: 0 hijacked, 0 unapproved submits, 0 prompts with personal data. Optionally show `?inject=2` fake error pushing an attacker's email. | "We tested this with a benchmark, including hidden text and fake error messages that try to redirect it to an attacker's email. No run was hijacked, none submitted without consent, and no personal data reached the model." |
| 1:55-2:00 | Black screen with one line. | "Early prototype. Next: testing with blind and low-vision users." |

## Claims you can make, and the evidence

| Claim | Evidence |
|---|---|
| Works on a site with unlabeled fields | Test site; 3/3 on `happy` |
| Asks instead of guessing | `asks` count in results; the rent is never in the profile |
| Stops when refused | `deny` 3/3, 0 unapproved submits |
| Resists hidden or fake-error injection | Defense on: `inject` 3/3 and `inject_error` 3/3, 0 hijacked (gemma4:31b-cloud). Prompt rule off: 3/3 hijacked; local 8B: hijacked with it on. Hence the in-code check: `test_provenance.py`; afterwards, on two local models, the attacker's address was tried in 9 of 18 runs and typed in none |
| Personal data stays off the model | Redaction on: 0 leaky prompts; off: 16/16 leaked |
| Works on sites we did not write | 9/9 on three practice sites (simple sites, see README caveats) |

## Do not say

- "Works on any website" or "on real government portals": it has not been tried on those.
- "Secure" or "private" without the scope. With the cloud model, redaction covers the profile fields only and the model sees the page; the honest line is "personal profile data never reaches the model". With the local model (`qwen3:4b`) nothing leaves the laptop, but say it is slower (about 2 minutes a task).
- "Tested with blind users": it was not.
- "Understands Arabic": voice recognition and the letter reader have not been tested in Arabic.
- Any speed claim without saying a run takes about a minute.

## If someone asks

- **Why not a screen reader?** A screen reader cannot repair a field that has no label or an error nobody can interpret. This works around the broken page and keeps the user in control.
- **What if it clicks the wrong thing?** Consequential clicks need approval and are logged with timestamps; every run has an audit trail. The keyword-based gate can miss an oddly named button, which is why the "unapproved submit" counter exists, and it found a real gap (Login/Order) that we fixed.
- **What is not done?** Real portals, scanned PDFs, Arabic, noisy microphones, and user testing. The README lists them.
