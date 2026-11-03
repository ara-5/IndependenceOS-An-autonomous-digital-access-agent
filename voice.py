"""Spoken interaction for the agent: the user hears the agent and answers by voice.

Voice(...).approve and Voice(...).answer plug straight into run_task(approve=..., answer=...).
Text-to-speech uses pyttsx3 (offline, Windows SAPI) when installed; speech input uses a
pluggable `listen` callable so any recogniser (e.g. Whisper) can be dropped in. Without
either, it falls back to printing and typing, so the flow is testable anywhere.
"""
import re

YES = {"yes", "yeah", "yep", "ok", "okay", "sure", "confirm", "approve", "go ahead", "do it",
       "نعم", "ايوه", "أيوه", "موافق", "تمام"}
NO = {"no", "nope", "stop", "cancel", "don't", "do not", "never", "wait",
      "لا", "لأ", "توقف", "الغاء", "إلغاء"}


def parse_yes_no(text):
    """True / False for a clear yes / no, None when unclear. 'No' wins over 'yes' in mixed
    replies ("yes... no wait") because a wrong approval is the costly mistake."""
    t = re.sub(r"[^\w\s']", " ", text.lower())
    words = set(t.split())
    def phrase(p):  # whole words only: "undo it" must not match "do it"
        return re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", t) is not None
    says_no = bool(words & NO) or any(phrase(p) for p in NO if " " in p)
    says_yes = bool(words & YES) or any(phrase(p) for p in YES if " " in p)
    if says_no:
        return False
    if says_yes:
        return True
    return None


class Voice:
    def __init__(self, listen=None, speak=None, max_repeats=3):
        self._listen = listen or (lambda: input("  (you) > "))
        self._speak = speak or self._default_speak()
        self.max_repeats = max_repeats
        self.transcript = []  # (speaker, text), for the audit trail

    @staticmethod
    def _default_speak():
        try:
            import pyttsx3
            engine = pyttsx3.init()

            def say(text):
                engine.say(text)
                engine.runAndWait()
            return say
        except Exception:
            return lambda text: None

    def say(self, text):
        print(f"  (agent) {text}")
        self.transcript.append(("agent", text))
        self._speak(text)

    def hear(self):
        text = self._listen()
        self.transcript.append(("user", text))
        return text

    def answer(self, question):
        self.say(question)
        return self.hear()

    def approve(self, question):
        """Ask for consent. Unclear answers are re-asked; silence or ambiguity ends as NO."""
        for _ in range(self.max_repeats):
            self.say(f"{question} Please say yes or no.")
            verdict = parse_yes_no(self.hear())
            if verdict is not None:
                return verdict
            self.say("Sorry, I didn't catch that.")
        self.say("I didn't get a clear answer, so I will not do that.")
        return False
