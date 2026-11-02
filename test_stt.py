"""Round trip: offline TTS speaks a sentence to a wav file, local Whisper transcribes it back."""
import pyttsx3
import pytest

from voice import parse_yes_no


def speak_to_wav(text, path):
    e = pyttsx3.init()
    e.save_to_file(text, str(path))
    e.runAndWait()


def test_spoken_yes_and_no_round_trip(tmp_path):
    from stt import transcribe
    for text, expected in [("Yes, go ahead and submit it.", True), ("No, please stop.", False)]:
        wav = tmp_path / "s.wav"
        speak_to_wav(text, wav)
        heard = transcribe(str(wav), language="en")
        assert parse_yes_no(heard) is expected, heard
