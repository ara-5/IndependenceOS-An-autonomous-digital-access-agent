"""Plain-language read-back of what is about to be sent, for informed consent.

Built from the values the agent actually typed (kept locally, never sent to the model), so
the user hears the real data before approving a final action.
"""
import re

# Actions that send or commit what was entered. Navigation and checkboxes do not need a read-back.
FINAL = re.compile(r"submit|confirm|send|pay|apply|order|register|sign ?up|book|buy|purchase|checkout|log ?in|sign ?in", re.I)


def is_final(label):
    return bool(FINAL.search(label))


def readback(entered, max_items=12):
    """entered: {field label: value}. Returns a sentence to speak, or '' if nothing was entered."""
    items = [(re.sub(r"[:*]+$", "", k).strip(), str(v).strip()) for k, v in entered.items() if str(v).strip()]
    if not items:
        return ""
    shown = items[-max_items:]
    parts = ", ".join(f"{k}: {v}" for k, v in shown)
    more = f" and {len(items) - len(shown)} earlier items" if len(items) > len(shown) else ""
    return f"This will send: {parts}{more}."
