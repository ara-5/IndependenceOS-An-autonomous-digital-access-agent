"""Explain an official letter or PDF in plain language.

Returns a short summary, the actions the person must take, and anything unclear. Every
action carries a verbatim quote from the document; quotes that are not really in the text
are flagged as unverified, because a blind user cannot check the source themselves.
"""
import argparse
import json
import re

from pypdf import PdfReader

from redact import scrub

MAX_CHARS = 6000  # keeps the prompt inside the model's context window

SYSTEM = """You explain official documents to a blind person who will hear your answer read aloud.
Reply with ONE JSON object, nothing else:
{"summary":"2-3 short, plain sentences: what this document is and what it wants",
 "actions":[{"what":"one thing the person must do","deadline":"date or null","quote":"exact words copied from the document that say this"}],
 "unclear":["anything ambiguous, missing or that needs a person to check"]}
Rules:
- Use only what the document says. Never guess amounts, dates or requirements.
- "quote" must be copied word for word from the document.
- If something is unclear, put it in "unclear" instead of guessing.
- Short sentences, everyday words, no jargon."""


def extract_text(path):
    return "\n".join((p.extract_text() or "") for p in PdfReader(path).pages).strip()


def _norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def explain(text, model, profile=None, llm=None):
    """Explain document text. Personal data from the profile is masked before the model sees it."""
    if llm is None:
        from agent import ask_llm  # imported lazily so tests need no browser stack
        llm = ask_llm
    if profile is None:
        raise ValueError("pass the user's profile so personal data is masked (use {} to opt out)")
    clean = scrub(text, profile) if profile else text
    truncated = len(clean) > MAX_CHARS
    raw = llm(model, [{"role": "system", "content": SYSTEM},
                      {"role": "user", "content": "DOCUMENT:\n" + clean[:MAX_CHARS] + "\n\nJSON:"}])
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", raw, re.S)
        data = json.loads(m.group(0)) if m else {}
    doc = _norm(clean[:MAX_CHARS])
    actions = []
    for a in data.get("actions", []) or []:
        quote = _norm(str(a.get("quote", "")))
        actions.append({"what": a.get("what", ""), "deadline": a.get("deadline"),
                        "quote": a.get("quote", ""), "verified": bool(quote) and quote in doc})
    return {"summary": data.get("summary", ""), "actions": actions,
            "unclear": list(data.get("unclear", []) or []), "truncated": truncated}


def to_speech(result):
    """The explanation as text suitable for reading aloud."""
    parts = [result["summary"]]
    if result["actions"]:
        parts.append(f"You need to do {len(result['actions'])} thing{'s' if len(result['actions']) != 1 else ''}.")
        for i, a in enumerate(result["actions"], 1):
            line = f"{i}. {a['what'].strip().rstrip('.')}"
            if a["deadline"]:
                line += f", by {a['deadline']}"
            if not a["verified"]:
                line += ". I could not confirm this in the document, so please check it with someone"
            parts.append(line + ".")
    if result["unclear"]:
        parts.append("Some things were unclear: " + "; ".join(u.strip().rstrip(".") for u in result["unclear"]) + ".")
    if result["truncated"]:
        parts.append("The document was long, so I only read the first part.")
    return " ".join(p for p in parts if p)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("--model", default="gemma4:31b-cloud")
    a = ap.parse_args()
    from agent import PROFILE
    print(to_speech(explain(extract_text(a.pdf), a.model, profile=PROFILE)))

