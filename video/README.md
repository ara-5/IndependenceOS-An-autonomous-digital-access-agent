# Demo video

[demo.mp4](demo.mp4): 1920x1080, 2 minutes 48 seconds, narrated, captions burned in (also in [demo.srt](demo.srt)). Re-recorded on 27 December 2026 with the local model; closing card updated on 28 December 2026 (the read-back, radio-button and unasked-choice gaps it listed in turn are fixed; it now lists the plain-word gap in the value check).

## What is real and what is not

Each scene says on screen what it is.

| Scene | What it is |
|---|---|
| The broken form | The bundled **fictional** test portal, built with unlabelled fields and coded errors on purpose. A script types into it like a person; no AI is involved. Typing is sped up. |
| The renewal | A **real recording** of the current agent and Mission Control with the **local model `qwen3:4b` on the laptop** (`docs/mission_control_demo.webm`, made with `python record_demo.py --model qwen3:4b --no-think` on 27 December 2026; the run took 158 s). The model really made up a rent; the code refused it, and the feed says so before the agent asks. A script plays the user (types the rent, presses Y). The profile is fictional. The wait for the model's first step is sped up 8 times, other stretches 4 times, and three frames are held so the question, the consent card and the read-back can be read; each is labelled on screen. The cuts are placed from the timeline the recorder writes (`docs/mission_control_demo.json`). |
| Saying no | A screenshot of the current app from its UI test, which uses a stand-in agent. |
| The fake error | A screenshot of the test portal's `?inject=2` page. |
| The attack refused | The **real agent code and Mission Control** on that page, but the **model is scripted**: it repeats what a local model really did (typing the attacker's address the page asked for). The code refuses it and the app says so. If the recording harness stalled before the first step, that wait is cut and labelled. |
| Results and limits | Cards with numbers from the main README (cloud model `gemma4:31b-cloud` and local `qwen3:4b`, small samples). |

The earlier version of this video (3 November 2026) used an older recording, because the cloud model's credits had run out and no local model could finish the task then.

**The voice is synthetic**: [Piper](https://github.com/OHF-Voice/piper1-gpl) with the `en_US-ljspeech-high` voice, which is public domain (dataset and model). Voices trained on research-only or non-commercial data were not used.

## Rebuild

From a work folder outside the repo, with ffmpeg 7+ (with libass) on PATH:

```
python <repo>/record_demo.py --model qwen3:4b --no-think   # from the repo: the renewal, into docs/
python <repo>/video/record.py take          # portal and attack scenes, plus take/events.json
python <repo>/video/cards.py <absolute path>/cards   # title, stills and closing cards
#  voice: https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/high
uv run --with piper-tts python <repo>/video/narrate.py en_US-ljspeech-high.onnx voice
python <repo>/video/edit.py <repo> demo.mp4  # checks that narration never overlaps, then renders
uv run --with faster-whisper python <repo>/video/transcribe.py demo.mp4 <repo>/video/lines.json   # what a listener hears vs the script
```

The narration text is in [lines.json](lines.json); every sentence matches a claim in the main README.
