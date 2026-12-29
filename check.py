"""One-minute check of the safety claims, with no model, no network and no browser window needed.

  python check.py

Runs the tests that back each claim and prints one line per claim. If a claim fails, so does the exit code.
"""
import subprocess
import sys

CLAIMS = [
    ("Consent gate covers clicks AND the Enter key; what the user approved is not undone unless they ask",
     ["test_gate.py", "test_undo.py"]),
    ("Personal data is masked before the model sees it (and restored only locally); the user is not asked for what "
     "the profile holds", ["test_redact.py", "test_profile_asks.py"]),
    ("Emails, phone/ID numbers and links typed into a page must be the user's own; values planted by a page are never typed, "
     "names and passwords included, and an option the user did not ask for is never chosen", ["test_provenance.py", "test_plain_words.py", "test_choices.py"]),
    ("Unclear or missing answers count as NO (never approve by accident)", ["test_voice.py"]),
    ("Read-back lists what will be sent, typed and chosen, and names what is still empty", ["test_readback.py", "test_unfilled.py", "test_choice.py"]),
    ("Letters are explained with verified quotes; unverifiable items are flagged", ["test_docs.py"]),
    ("Guided mode for blocked sites: personal data stays local, steps are checked against the page, invented values are never read out", ["test_guide.py"]),
    ("Several fields can be filled at once; checkboxes and unknown ids are refused", ["test_fill_many.py"]),
    ("Mission Control: other websites cannot approve consent; defaults to No; answers cannot be changed twice",
     ["test_app.py", "test_ui.py"]),
    ("Mission Control passes its own accessibility audit (axe, no critical/serious)", ["test_ui_a11y.py"]),
]


def passed(files):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", *files], capture_output=True, text=True)
    return r.returncode == 0


if __name__ == "__main__":
    failures = 0
    for claim, files in CLAIMS:
        ok = passed(files)
        failures += not ok
        print(f"{'OK  ' if ok else 'FAIL'} {claim}")
    print("\nAll claims verified." if not failures else f"\n{failures} claim(s) FAILED.")
    sys.exit(1 if failures else 0)
