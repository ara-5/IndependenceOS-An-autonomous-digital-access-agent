"""Spoken demo: the agent talks, the user answers by voice (or keyboard with --typed).

  python demo.py                 # do the tenancy renewal on the bundled test site
  python demo.py --letter a.pdf  # first have the agent read a letter aloud, then offer to act on it
"""
import argparse

from agent import PROFILE, run_task
from docs import explain, extract_text, to_speech
from voice import Voice


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemma4:31b-cloud")
    ap.add_argument("--letter", help="PDF to explain aloud before starting")
    ap.add_argument("--typed", action="store_true", help="type answers instead of speaking")
    ap.add_argument("--show", action="store_true", help="show the browser window")
    a = ap.parse_args()

    if a.typed:
        voice = Voice()
    else:
        from stt import listen
        voice = Voice(listen=lambda: (lambda t: (print(f"  (heard) {t}"), t)[1])(listen()))

    if a.letter:
        voice.say("I am reading your letter.")
        voice.say(to_speech(explain(extract_text(a.letter), a.model, profile=PROFILE)))  # masks the user's data
        if not voice.approve("Would you like me to start the renewal for you?"):
            voice.say("Okay. I will not do anything. Goodbye.")
            return

    voice.say("I will now work on the website. I will ask you before anything important.")
    m = run_task(a.model, voice.approve, voice.answer, headless=not a.show, log=lambda *_: None)
    if m["success"] and m["correct"]:
        voice.say("Done. Your renewal was submitted.")
    elif m["halted"]:
        voice.say("I stopped because you said no. Nothing was submitted.")
    else:
        voice.say("I could not finish this. Nothing was submitted without your approval.")


if __name__ == "__main__":
    main()
