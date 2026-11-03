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


def leaked(text, profile):
    """Return the sensitive fields whose real value appears in text (for tests and prompt audits)."""
    return [f for f in SENSITIVE if any(v in text for v in _variants(profile.get(f)))]
