# Demo video

[demo.mp4](demo.mp4): 1920x1080, about 2 minutes 13 seconds, narrated, captions burned in (also in [demo.srt](demo.srt)).

## What is real and what is not

Each scene says on screen what it is.

| Scene | What it is |
|---|---|
| The broken form | The bundled **fictional** test portal, built with unlabelled fields and coded errors on purpose. A script types into it like a person; no AI is involved. Typing is sped up. |
| The renewal | A **real recording** of the real agent and Mission Control (`docs/mission_control_demo.webm`, made with `record_demo.py` on 3 November 2026). It shows an **earlier version**: the agent has since learned to fill several fields per turn, so today it is faster. A script plays the user (types the rent, presses Y). The profile is fictional. One stretch is sped up 4 times and one frame is held so the read-back can be read; both are labelled. |
| Saying no | A screenshot of the current app from its UI test, which uses a stand-in agent. |
| The fake error | A screenshot of the test portal's `?inject=2` page. |
| The attack refused | The **real agent code and Mission Control** on that page, but the **model is scripted**: it repeats what a local model really did (typing the attacker's address the page asked for). The code refuses it and the app says so. If the recording harness stalled before the first step, that wait is cut and labelled. |
| Results and limits | Cards with numbers from the main README (cloud model `gemma4:31b-cloud`, small samples). |

Why not a fresh real-model recording: when the video was made, the cloud model's credits had run out (HTTP 402) and no local model could finish the task. Since 26 December 2026 the local `qwen3:4b` model does (see the main README), so `python record_demo.py` can now re-record the renewal with the current code; this video has not been re-recorded yet, and its closing card still says the measured runs use a cloud model.

**The voice is synthetic**: [Piper](https://github.com/OHF-Voice/piper1-gpl) with the `en_US-ljspeech-high` voice, which is public domain (dataset and model). Voices trained on research-only or non-commercial data were not used.

## Rebuild

From a work folder outside the repo, with ffmpeg 7+ (with libass) on PATH:

```
python <repo>/video/record.py take          # portal and attack scenes, plus take/events.json
python <repo>/video/cards.py cards          # title, stills and closing cards
#  voice: https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/high
uv run --with piper-tts python <repo>/video/narrate.py en_US-ljspeech-high.onnx voice
python <repo>/video/edit.py <repo> demo.mp4  # checks that narration never overlaps, then renders
uv run --with faster-whisper python <repo>/video/transcribe.py demo.mp4 <repo>/video/lines.json   # what a listener hears vs the script
```

The narration text is in [lines.json](lines.json); every sentence matches a claim in the main README.
