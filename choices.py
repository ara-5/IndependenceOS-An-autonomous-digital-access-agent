"""Was this choice asked for? Checked in code, like the value check in redact.py.

Found on the practice pizza order: asked for "a medium pizza with bacon", the local model ticked Extra Cheese as well,
in every run. In a group of options (radio buttons, or two or more checkboxes) where the user named at least one
option, choosing an option the user did not name is refused, and the read-back says "Not asked for: ...". In a group
the user said nothing about, the model may still choose; the read-back says what was chosen.

"what the user said" is the goal plus every answer the user gave, kept on this computer.
"""
import re

# words that say nothing about which option is meant ("Extra Cheese" is about cheese)
STOP = {"extra", "with", "and", "the", "for", "add", "added", "option", "please", "none", "other", "any", "yes",
        "all", "only", "one", "more", "less", "standard", "regular", "default", "plus", "free", "item", "choice"}
NEGATION = re.compile(r"\b(?:no|without|not|never|except|minus|hold)\b")


def _words(text):
    return re.findall(r"[a-z0-9\u0600-\u06ff]+", str(text).lower())


def _stem(word):
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def mentioned(label, said):
    """True if the user named this option: one of its telling words appears in what they said, not after "no",
    "without" or "not" ("no onion" does not ask for onion)."""
    keys = {_stem(w) for w in _words(label) if len(w) >= 3 and w not in STOP}
    if not keys:
        return False
    toks = _words(" ".join(str(s) for s in said if s))
    for i, t in enumerate(toks):
        if _stem(t) in keys and not NEGATION.search(" ".join(toks[max(0, i - 3):i])):
            return True
    return False


def not_asked(options, picked, said):
    """The picked options the user did not ask for, in a group where they named at least one option; else []."""
    named = [o for o in options if mentioned(o, said)]
    if not named:
        return []
    return [p for p in picked if p not in named]


def unasked_choice(el, elements, said):
    """Why choosing element `el` (a radio button or checkbox about to be clicked on) adds what the user did not ask
    for, or None. Unticking, and groups the user said nothing about, are never refused."""
    if el["kind"] not in ("input:radio", "input:checkbox") or el.get("checked") or not el.get("group"):
        return None
    same = [e for e in elements.values() if e["kind"] == el["kind"] and e.get("group") == el["group"]]
    if len(same) < 2:
        return None
    named = [e["label"] for e in same if mentioned(e["label"], said)]
    if not named or el["label"] in named:
        return None
    return f'the user asked for {", ".join(chr(34) + n + chr(34) for n in named)} here, not "{el["label"]}"'
