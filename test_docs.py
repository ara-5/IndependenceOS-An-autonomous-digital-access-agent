import json

from docs import explain, extract_text, to_speech

LETTER = ("Dear Tenant. Your tenancy contract expires on 31 December 2026. "
          "You must renew it online before 15 December 2026. Bring a copy of your Emirates ID.")


def make_pdf(path, text):
    """Smallest valid one-page PDF with the given text (pypdf rebuilds the xref table)."""
    stream = f"BT /F1 12 Tf 50 700 Td ({text}) Tj ET"
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
            "/Resources << /Font << /F1 5 0 R >> >> >>",
            f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = "%PDF-1.4\n" + "".join(f"{i} 0 obj\n{o}\nendobj\n" for i, o in enumerate(objs, 1))
    path.write_bytes((out + "trailer\n<< /Root 1 0 R /Size 6 >>\nstartxref\n0\n%%EOF\n").encode())


def fake_llm(reply):
    return lambda model, messages: json.dumps(reply)


def test_extract_text_from_pdf(tmp_path):
    p = tmp_path / "letter.pdf"
    make_pdf(p, "Renew by 15 December 2026")
    assert "Renew by 15 December 2026" in extract_text(str(p))


def test_quotes_are_verified_against_the_document():
    reply = {"summary": "Renew your tenancy.",
             "actions": [{"what": "Renew online", "deadline": "15 December 2026",
                          "quote": "You must renew it online  before 15 December 2026"},
                         {"what": "Pay a 500 AED fee", "deadline": None, "quote": "pay a fee of 500 AED"}],
             "unclear": []}
    r = explain(LETTER, "m", profile={}, llm=fake_llm(reply))
    assert [a["verified"] for a in r["actions"]] == [True, False]


def test_unverified_action_is_flagged_when_spoken():
    reply = {"summary": "S.", "actions": [{"what": "Pay a fee", "deadline": None, "quote": "made up"}], "unclear": ["amount?"]}
    spoken = to_speech(explain(LETTER, "m", profile={}, llm=fake_llm(reply)))
    assert "could not confirm" in spoken and "amount?" in spoken


def test_personal_data_is_masked_before_the_model_sees_it():
    seen = []
    explain("Tenant 784-1990-1234567-1 must renew.", "m",
            profile={"emirates_id": "784-1990-1234567-1"},
            llm=lambda model, msgs: (seen.append(msgs[1]["content"]), "{}")[1])
    assert "784-1990" not in seen[0] and "{{emirates_id}}" in seen[0]


def test_long_documents_are_truncated_and_say_so():
    r = explain("x " * 5000, "m", profile={}, llm=fake_llm({"summary": "S", "actions": [], "unclear": []}))
    assert r["truncated"] and "only read the first part" in to_speech(r)

