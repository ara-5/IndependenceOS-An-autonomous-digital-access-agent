"""Make one WAV per narration line with Piper, offline. Prints each line's length."""
import json, sys, wave
from pathlib import Path
from piper import PiperVoice, SynthesisConfig

voice_path, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = json.loads((Path(__file__).parent / "lines.json").read_text(encoding="utf-8"))
voice = PiperVoice.load(str(voice_path))
config = SynthesisConfig(length_scale=1.05)
out.mkdir(parents=True, exist_ok=True)
lengths = {}
for key, text in lines.items():
    path = out / f"{key}.wav"
    with wave.open(str(path), "wb") as wav:
        voice.synthesize_wav(text if isinstance(text, str) else text["say"], wav, syn_config=config)
    with wave.open(str(path)) as wav:
        lengths[key] = round(wav.getnframes() / wav.getframerate(), 2)
    print(f"{key}: {lengths[key]}s")
(out / "lengths.json").write_text(json.dumps(lengths, indent=1))
print("total", round(sum(lengths.values()), 1))
