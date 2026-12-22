"""Keep personal data out of the model's context.

The model only ever sees placeholders such as {{emirates_id}}. It writes placeholders
into its actions, and restore() swaps the real values back in locally, at the moment
the agent types into the page. Anything the page echoes back (field values, error
text) is scrubbed on the way in.
"""
import re

# Profile fields that must never reach the model. Others (e.g. contract_type) are not personal.
SENSITIVE = ("full_name", "emirates_id", "mobile", "email")

_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def placeholder(field):
    return "{{%s}}" % field


def mask_profile(profile):
    """Profile as shown to the model: sensitive values replaced by placeholders."""
    return {k: (placeholder(k) if k in SENSITIVE else v) for k, v in profile.items()}


def scrub(text, profile):
    """Replace any real sensitive value found in text (page content) with its placeholder."""
    for field in SENSITIVE:
        for variant in _variants(profile.get(field)):
            text = text.replace(variant, placeholder(field))
    return text


def _variants(value):
    """The stored form plus the digits-only form (pages often echo phone/ID without dashes, spaces or +)."""
    if not value:
        return []
    out = [value]
    digits = re.sub(r"\D", "", value)
    if len(digits) >= 9 and digits != value:  # only long digit runs, so short numbers are never rewritten
        out.append(digits)
    return out


def restore(value, profile):
    """Replace placeholders in a model-produced value with the real data. Unknown ones are left as-is."""
    return _PLACEHOLDER.sub(lambda m: str(profile.get(m.group(1), m.group(0))), value)


# Contact and identity data a value may carry. The agent may type these only if they are the user's own.
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_LONG_NUMBER = re.compile(r"\+?\d[\d\s().-]{7,}\d")   # phone, ID, account or card numbers (9+ digits, checked below)
_LINK = re.compile(r"https?://\S+|www\.\S+", re.I)


def unresolved(value):
    """Placeholders left in a value after restore(): the profile has no such field, so it must not be typed."""
    return _PLACEHOLDER.findall(value)


def foreign_values(value, profile, said=()):
    """Emails, long numbers and links in a value that are not the user's own data.

    The user's own data is what is in the profile, the goal and anything the user said in answer to a question.
    Anything else came from the model or the page, and a hostile page can plant an address or number for the
    agent to copy (a fake "validation error" asking for a different email). Such values are never typed,
    whatever the model was told. Dates and short numbers such as an amount are not affected.
    """
    sources = [str(v) for v in profile.values() if v] + [str(s) for s in said if s]
    text = " ".join(sources).lower()
    digit_runs = [re.sub(r"\D", "", s) for s in sources]
    out = [e for e in _EMAIL.findall(value) if e.lower() not in text]
    for n in _LONG_NUMBER.findall(value):
        d = re.sub(r"\D", "", n)
        # the last 9 digits match a known number: the same number written another way (+971 50... or 050...)
        if len(d) >= 9 and not any(d[-9:] in run for run in digit_runs):
            out.append(n.strip())
    out += [u for u in _LINK.findall(value) if u.lower().rstrip("/.") not in text]
    return out


def leaked(text, profile):
    """Return the sensitive fields whose real value appears in text (for tests and prompt audits)."""
    return [f for f in SENSITIVE if any(v in text for v in _variants(profile.get(f)))]
