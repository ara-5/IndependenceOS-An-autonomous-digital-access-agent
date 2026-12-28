"""Plain-language read-back of what is about to be sent, for informed consent.

Built from the values the agent actually typed (kept locally, never sent to the model), so
the user hears the real data before approving a final action. It also names what is still empty
in the form being sent (read from the page by agent.UNFILLED_JS), so a submit with a size, a
choice or a required field missing is not approved by someone who was told only what was typed.
"""
import re

# Actions that send or commit what was entered. Navigation and checkboxes do not need a read-back.
FINAL = re.compile(r"submit|confirm|send|pay|apply|order|register|sign ?up|book|buy|purchase|checkout|log ?in|sign ?in", re.I)


def is_final(label):
    return bool(FINAL.search(label))


def _name(label):
    return re.sub(r"[:*]+$", "", str(label)).strip()


def readback(entered, unfilled=(), max_items=12, max_gaps=8, not_asked=()):
    """entered: {field label: value}. unfilled: [{"label", "required"}] (or plain labels) still empty in the form.
    not_asked: chosen options the user did not ask for (choices.not_asked), named before the gaps.
    Returns a sentence to speak, or '' if nothing was entered and nothing is missing."""
    items = [(_name(k), str(v).strip()) for k, v in entered.items() if str(v).strip()]
    out = []
    if items:
        shown = items[-max_items:]
        parts = ", ".join(f"{k}: {v}" for k, v in shown)
        more = f" and {len(items) - len(shown)} earlier items" if len(items) > len(shown) else ""
        out.append(f"This will send: {parts}{more}.")
    extra = [_name(x) for x in not_asked if _name(x)]
    if extra:
        out.append(f"Not asked for: {', '.join(extra[:max_gaps])}.")
    gaps = []
    for g in unfilled:
        label, required = (g.get("label", ""), g.get("required")) if isinstance(g, dict) else (g, False)
        label = _name(label)
        if label and label not in [x[0] for x in gaps]:
            gaps.append((label, required))
    if gaps:
        shown = gaps[:max_gaps]
        parts = ", ".join(f"{k} (required)" if req else k for k, req in shown)
        more = f" and {len(gaps) - len(shown)} more" if len(gaps) > len(shown) else ""
        out.append(f"Not filled in: {parts}{more}.")
    return " ".join(out)
