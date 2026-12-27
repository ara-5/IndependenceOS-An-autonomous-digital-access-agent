"""Cut the demo video from the recordings, stills and cards, with narration and burned-in captions.

Usage, run from a work folder that holds take/ (record.py), cards/ (cards.py) and voice/ (narrate.py):
  python <repo>/video/edit.py <repo> OUT.mp4
Needs ffmpeg 7 or later, with libass, on PATH.

Sources:
  mc      docs/mission_control_demo.webm: the REAL agent and Mission Control (record_demo.py), here with the
          local model qwen3:4b on the laptop; a script plays the user; fictional profile. Cut by the timeline
          record_demo.py writes beside it (docs/mission_control_demo.json), so a new recording needs no new numbers.
  portal  take/portal.webm: the test portal, a person filling it in (no AI).
  attack  take/attack.webm: real agent code and app; the model is scripted and replays a real attack.
"""
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

FFMPEG = shutil.which("ffmpeg") or sys.exit("ffmpeg is not on PATH")
repo, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
lines = json.loads((repo / "video" / "lines.json").read_text(encoding="utf-8"))
length = {}
for k in lines:
    with wave.open(f"voice/{k}.wav") as w:
        length[k] = w.getnframes() / w.getframerate()
E = json.loads(Path("take/events.json").read_text())

VIDEO = {"mc": str(repo / "docs" / "mission_control_demo.webm"), "portal": "take/portal.webm", "attack": "take/attack.webm"}
STILL = {"stopped": "cards/stopped.png", "inject": "cards/inject_page.png"}   # 1920x928, captions go below
CARD = {"title": "cards/title.png", "results": "cards/results.png", "close": "cards/close.png"}  # 1920x1080

# The attack scene: the agent's own start-up sometimes waits ~30 s inside the recording harness. Cut that, and say so,
# only when it happened; the narration ends as the refusal appears on screen.
a = E["attack"]
ATTACK_LABEL = "Real agent code and app. The model is scripted, replaying a real attack."
a0, a_lead = a["shown"] - 0.5, a["start"] + 2.0
with wave.open("voice/09_blocked.wav") as w:
    n09 = w.getnframes() / w.getframerate()
if a["continue"] - 4.4 > a_lead + 1.0:
    a1 = a["continue"] - 4.4
    off = max(0.35, a["blocked"] + 0.5 - n09 - a1 + (a_lead - a0))
    attack_pieces = [("attack", a0, a_lead, 1, ("09_blocked", off), ATTACK_LABEL),
                     ("attack", a1, a["end"], 1, None, f"Cut here: {a1 - a_lead:.0f} s of start-up waiting removed")]
else:
    off = max(0.35, a["blocked"] + 0.5 - n09 - a0)
    attack_pieces = [("attack", a0, a["end"], 1, ("09_blocked", off), ATTACK_LABEL)]
# The renewal: cut by the recording's own timeline (seconds into the video).
T = json.loads((repo / "docs" / "mission_control_demo.json").read_text(encoding="utf-8"))
ev = T["events"]
first = lambda kind, after=0.0: next(e["t"] for e in ev if e["kind"] == kind and e["t"] > after)
t_fill = first("fill")
t_block = next((e["t"] for e in ev if e["kind"] == "value_blocked" and e.get("cause") == "invented"), None)
t_ask = first("ask")
t_typed = first("fill", t_ask)            # the rent the user gave
t_consent, t_read, t_end = first("consent"), first("readback"), first("finished")
day = T["recorded"]
on_laptop = "" if T["model"].endswith("-cloud") else " on this laptop"
MC_LABEL = f"Real recording, {day}. Model {T['model']}{on_laptop}. A script plays the user. Fictional data."
assert t_block is not None or "made up" not in lines["04_ask"], (
    "line 04_ask says the model made up a rent, but this recording has no such refusal: change the line")
with wave.open("voice/02_start.wav") as w:
    n02 = w.getnframes() / w.getframerate()
mc = [("mc", 0.0, 3.0, 1, ("02_start", 0.35), MC_LABEL)]
if t_fill - 1.2 - 3.0 > 6:                # the first model step on a cold laptop: shown sped up, and said
    mc.append(("mc", 3.0, t_fill - 1.2, 8, None, "Waiting for the model's first step: sped up 8 times"))
lead = sum((s[2] - s[1]) / s[3] for s in mc)
mc.append(("mc", t_fill - 1.2, t_fill + 18, 1, ("03_private", max(0.3, 0.35 + n02 + 0.5 - lead)), None))
# the made-up rent being refused, then the question (if the model asked straight away, start at the question)
at = (t_block if t_block is not None else t_ask) - 2.5
mc += [("mc", t_fill + 18, at, 4, None, "Sped up 4 times"),
       ("mc", at, t_ask + 0.6, 1, ("04_ask", 2.8), None),
       # the script answers in about a second; hold the question and the consent card so they can be read
       (("freeze", "mc"), t_ask + 0.6, 2.5, 1, None, "Paused so the question can be read"),
       ("mc", t_ask + 0.6, t_typed + 1.0, 1, None, None),
       ("mc", t_typed + 1.0, t_consent - 1.0, 4, None, "Sped up 4 times"),
       ("mc", t_consent - 1.0, t_consent + 0.9, 1, ("05_consent", 1.2), None),
       (("freeze", "mc"), t_consent + 0.9, 5.0, 1, None, "Paused so the card can be read"),
       ("mc", t_consent + 0.9, t_consent + 9.0, 1, None, None),
       ("mc", t_consent + 9.0, t_read - 0.2, 4, None, "Sped up 4 times"),
       ("mc", t_read - 0.2, t_read + 0.7, 1, ("06_readback", 0.4), None),
       (("freeze", "mc"), t_read + 0.7, 5.6, 1, None, "Paused so the read-back can be read"),
       ("mc", t_read + 0.7, t_end + 2.3, 1, None, None)]

# (source, start, end, speed, narration (key, offset into this piece) or None, label or None)
# "freeze" pieces hold one frame of a video: (("freeze", src), at, duration, ...)
p_err = E["portal"]["error"]
segments = [
    ("title", 0, 3.5, 1, None, None),
    ("portal", 1.0, p_err, 1.6, ("01_problem", 0.35), "Fictional test portal, built with these flaws on purpose. Typing sped up."),
    ("portal", p_err, E["portal"]["end"], 1, None, None),
    *mc,
    ("stopped", 0, 5.6, 1, ("07_no", 0.35), "Current app, test run with a stand-in agent"),
    ("inject", 0, 11.3, 1, ("08_attack", 0.35), "The test portal shows a fake error"),
    *attack_pieces,
    ("results", 0, max(13.8, length["10_results"] + 1.0), 1, ("10_results", 0.35), None),
    ("close", 0, 7.6, 1, ("11_close", 0.35), None),
]
EXTRA = {}

dur = lambda s: (s[2] if isinstance(s[0], tuple) else (s[2] - s[1]) / s[3])
t, placed = 0.0, []
for i, s in enumerate(segments):
    if s[4]:
        placed.append((s[4][0], t + s[4][1]))
    if i in EXTRA:
        placed.append((EXTRA[i][0], t + EXTRA[i][1]))
    t += dur(s)
total = t
placed.sort(key=lambda p: p[1])
for (k1, s1), (k2, s2) in zip(placed, placed[1:]):
    assert s1 + length[k1] + 0.25 <= s2, f"narration {k1} runs into {k2} by {s1 + length[k1] + 0.25 - s2:.2f}s"
assert placed[-1][1] + length[placed[-1][0]] <= total, "closing narration runs past the end"
assert sorted(k for k, _ in placed) == sorted(lines), "every narration line is used exactly once"
# pieces of one recording must not overlap or run backwards
for src in VIDEO:
    pieces = [(s[1], s[2]) for s in segments if s[0] == src]
    for (a1, b1), (a2, b2) in zip(pieces, pieces[1:]):
        assert b1 > a1 and a2 >= b1 - 0.01, f"{src} pieces overlap: {a1}-{b1} then {a2}-{b2}"


def chunks(text, limit=72):
    parts = re.split(r"(?<=[.,:])\s+", text)
    merged = []
    for p in parts:
        if merged and len(merged[-1]) + 1 + len(p) <= limit and not merged[-1].endswith("."):
            merged[-1] += " " + p
        else:
            merged.append(p)
    return merged


def stamp(s):
    ms = round(s * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


cues = []
for key, start in placed:
    parts = chunks(lines[key])
    weights = [len(p) + 8 for p in parts]
    at = start
    for p, w in zip(parts, weights):
        d = length[key] * w / sum(weights)
        cues.append((at, at + d, p))
        at += d
srt = out.with_suffix(".srt")
srt.write_text("\n".join(f"{i}\n{stamp(a)} --> {stamp(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues, 1)), encoding="utf-8")

FONT = "C\\:/Windows/Fonts/calibrib.ttf"
inputs, index = [], {}
for name, path in VIDEO.items():
    index[name] = len(index)
    inputs += ["-i", path]
for name, path in {**STILL, **CARD}.items():
    index[name] = len(index)          # count inputs, not arguments: "-loop 1 -i x" is one input
    inputs += ["-loop", "1", "-i", path]
labels = Path("labels")
labels.mkdir(exist_ok=True)
graph, names = [], []
for i, s in enumerate(segments):
    src, start, end, speed, _, label = s
    frame = (lambda n: f"[{index[n]}:v]")
    if isinstance(src, tuple):  # one frame held
        v = src[1]
        chain = f"{frame(v)}trim=start={start:.3f}:end={start + 0.04:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={end:.3f},trim=duration={end:.3f}"
    elif src in VIDEO:
        v = src
        chain = f"{frame(v)}trim=start={start:.3f}:end={end:.3f},setpts=(PTS-STARTPTS)/{speed}"
    else:
        v = src
        chain = f"{frame(v)}trim=duration={end - start:.3f},setpts=PTS-STARTPTS"
    if v == "mc":
        chain += ",fps=30,scale=-2:928,pad=1920:1080:(ow-iw)/2:0:color=0x070B14"
    elif v in CARD:
        chain += ",fps=30,scale=1920:1080"
    else:
        chain += ",fps=30,scale=1920:928,pad=1920:1080:0:0:color=0x0B1426"
    if label:
        lf = labels / f"{i:02d}.txt"
        lf.write_text(label, encoding="utf-8")
        chain += (f",drawtext=fontfile='{FONT}':textfile='{lf.as_posix()}':fontsize=32:fontcolor=white:"
                  f"box=1:boxcolor=0x0B1426@0.9:boxborderw=16:x=w-tw-46:y=892-th:enable='lt(t,5)'")
    graph.append(chain + f",setsar=1,format=yuv420p[v{i}]")
    names.append(f"[v{i}]")
graph.append("".join(names) + f"concat=n={len(names)}:v=1:a=0[cat]")
style = "FontName=Calibri,FontSize=15,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=0,Shadow=0,Alignment=2,MarginV=14"
assert ":" not in srt.as_posix(), "give OUT as a relative path: a drive colon breaks the subtitles filter"
graph.append(f"[cat]subtitles='{srt.as_posix()}':force_style='{style}'[vout]")
audio0 = len(index)
for j, (key, start) in enumerate(placed):
    inputs += ["-i", f"voice/{key}.wav"]
    ms = round(start * 1000)
    graph.append(f"[{audio0 + j}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[a{j}]")
graph.append("".join(f"[a{j}]" for j in range(len(placed))) + f"amix=inputs={len(placed)}:normalize=0,apad,atrim=duration={total:.3f},loudnorm=I=-16:TP=-1.5[aout]")
script = out.with_suffix(".filter.txt")
script.write_text(";\n".join(graph), encoding="utf-8")
cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *inputs, "-/filter_complex", str(script),
       "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)]
subprocess.run(cmd, check=True)
print(f"wrote {out} ({total:.1f}s); narration starts:", {k: round(s, 1) for k, s in placed})
