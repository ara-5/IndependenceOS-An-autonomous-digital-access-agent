"""Local speech-to-text: microphone -> faster-whisper. Audio never leaves the device.

listen() records until the speaker pauses, then transcribes. It plugs into Voice(listen=...).
"""
import numpy as np

RATE = 16000
_model = None


def _get_model(size="base"):
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(size, device="cpu", compute_type="int8")
    return _model


def transcribe(audio, language=None):
    """audio: float32 mono array at 16 kHz (or a wav path). Returns the text, '' if nothing was said."""
    segments, _ = _get_model().transcribe(audio, language=language, vad_filter=True, beam_size=1)
    return " ".join(s.text.strip() for s in segments).strip()


def record(max_seconds=12, silence_seconds=1.2, threshold=0.015, wait_seconds=6):
    """Record from the default microphone until speech ends. Returns float32 audio, or None if nobody spoke."""
    import sounddevice as sd
    block = int(RATE * 0.1)
    chunks, quiet, spoke, waited = [], 0.0, False, 0.0
    with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=block) as stream:
        while len(chunks) * 0.1 < max_seconds:
            data, _ = stream.read(block)
            loud = float(np.abs(data).mean()) > threshold
            if loud:
                spoke, quiet = True, 0.0
            elif spoke:
                quiet += 0.1
            else:
                waited += 0.1
            if spoke:
                chunks.append(data[:, 0])
            if (spoke and quiet >= silence_seconds) or (not spoke and waited >= wait_seconds):
                break
    return np.concatenate(chunks) if chunks else None


def listen(language=None):
    """Hear one utterance. Returns '' when nobody spoke (the Voice layer treats that as unclear -> no)."""
    audio = record()
    return transcribe(audio, language) if audio is not None else ""
