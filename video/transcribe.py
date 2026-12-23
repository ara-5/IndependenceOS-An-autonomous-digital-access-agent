import json, sys, difflib, re
from faster_whisper import WhisperModel
model = WhisperModel("small.en", device="cpu", compute_type="int8")
segs, _ = model.transcribe(sys.argv[1], beam_size=5)
heard = " ".join(s.text.strip() for s in segs)
script = " ".join(v if isinstance(v, str) else v["say"] for v in json.load(open(sys.argv[2], encoding="utf-8")).values())
norm = lambda t: re.sub(r"[^a-z0-9 ]", "", t.lower().replace("-", " ")).split()
a, b = norm(script), norm(heard)
sm = difflib.SequenceMatcher(None, a, b)
print("word match:", round(sm.ratio() * 100, 1), "%")
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op != "equal": print(f"  {op}: script={' '.join(a[i1:i2])!r} heard={' '.join(b[j1:j2])!r}")
