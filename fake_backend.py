
import math
import os
import struct
import time
import wave
from pathlib import Path
from tempfile import TemporaryDirectory


SAMPLE_RATE = 16_000
CHANNELS = 1
SAMPLE_WIDTH = 2


class FakeBackend:
    """Generate a synthetic tone for offline testing."""

    def synthesize(self, text, output_path):
        duration = min(max(len(text) * 0.04, 0.4), 3.0)
        frequency = 440
        total_samples = int(SAMPLE_RATE * duration)

        audio_data = bytearray()

        for i in range(total_samples):
            sample = math.sin(
                2 * math.pi * frequency * i / SAMPLE_RATE
            )
            audio_data.extend(struct.pack("<h", int(sample * 8000)))

        with wave.open(str(output_path), "wb") as wav_file:
            wav_file.setnchannels(CHANNELS)
            wav_file.setsampwidth(SAMPLE_WIDTH)
            wav_file.setframerate(SAMPLE_RATE)
            wav_file.writeframes(audio_data)


class AzureSpeechBackend:
    """Optional real Egyptian Arabic speech provider."""

    def synthesize(self, text, output_path):
        try:
            import azure.cognitiveservices.speech as speechsdk
        except ImportError as exc:
            raise RuntimeError(
                "Azure Speech SDK is missing. Install "
                "azure-cognitiveservices-speech."
            ) from exc

        key = os.getenv("AZURE_SPEECH_KEY")
        region = os.getenv("AZURE_SPEECH_REGION")

        if not key or not region:
            raise RuntimeError(
                "Set AZURE_SPEECH_KEY and AZURE_SPEECH_REGION "
                "to use Azure Speech."
            )

        voice = os.getenv(
            "AZURE_SPEECH_VOICE",
            "ar-EG-SalmaNeural"
        )

        speech_config = speechsdk.SpeechConfig(
            subscription=key,
            region=region
        )

        speech_config.speech_synthesis_voice_name = voice

        speech_config.set_speech_synthesis_output_format(
            speechsdk.SpeechSynthesisOutputFormat.Riff16Khz16BitMonoPcm
        )

        audio_config = speechsdk.audio.AudioOutputConfig(
            filename=str(output_path)
        )

        synthesizer = speechsdk.SpeechSynthesizer(
            speech_config=speech_config,
            audio_config=audio_config
        )

        result = synthesizer.speak_text_async(text).get()

        if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
            details = getattr(result, "cancellation_details", None)
            message = getattr(details, "error_details", None) or result.reason
            raise RuntimeError(f"Azure synthesis failed: {message}")


def _get_backend(provider=None):
    if provider is not None and hasattr(provider, "synthesize"):
        return provider, provider.__class__.__name__

    name = (
        provider or os.getenv("TTS_PROVIDER", "fake")
    ).lower()

    if name == "fake":
        return FakeBackend(), "fake"

    if name == "azure":
        return AzureSpeechBackend(), "azure"

    raise ValueError(f"Unknown TTS provider: {name}")


def _validate_wav(output_path):
    if not output_path.is_file():
        raise ValueError("Backend did not create a WAV file.")
    with wave.open(str(output_path), "rb") as audio:
        pcm_format = (audio.getnchannels(), audio.getsampwidth(), audio.getframerate())
        if pcm_format != (CHANNELS, SAMPLE_WIDTH, SAMPLE_RATE) or audio.getcomptype() != "NONE":
            raise ValueError("Expected mono, 16-bit PCM at 16 kHz.")
        frames_remaining = audio.getnframes()
        if not frames_remaining:
            raise ValueError("WAV contains no audio frames.")
        while frames_remaining:
            frame_count = min(frames_remaining, SAMPLE_RATE)
            if len(audio.readframes(frame_count)) != frame_count * SAMPLE_WIDTH:
                raise ValueError("WAV audio is truncated.")
            frames_remaining -= frame_count


def synthesize_wav(text, output_path, provider=None) -> dict:
    """Generate a mono 16-bit, 16 kHz WAV file."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must be a non-empty string.")

    output_path = Path(output_path)
    backend, backend_name = _get_backend(provider)
    start_time = time.perf_counter()

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".tts-", dir=output_path.parent) as directory:
            staging_path = Path(directory) / "speech.wav"
            backend.synthesize(text, staging_path)
            _validate_wav(staging_path)
            staging_path.replace(output_path)
    except Exception as exc:
        raise RuntimeError(
            f"{backend_name} TTS backend failed: {exc}"
        ) from exc

    latency_ms = (time.perf_counter() - start_time) * 1000

    return {
        "path": str(output_path),
        "latency_ms": round(latency_ms, 2),
    }


def play_wav(output_path):
    """Optionally play a WAV file through the laptop speakers."""

    try:
        import simpleaudio
    except ImportError as exc:
        raise RuntimeError(
            "Speaker playback requires the optional simpleaudio package."
        ) from exc

    audio = simpleaudio.WaveObject.from_wave_file(str(output_path))
    audio.play().wait_done()


def reply_with_optional_speech(
    text,
    output_path,
    play_audio=False,
    provider=None,
    playback=None,
):
    """Return the original caption and an explicit synthesis/playback status.

    An injected playback callback receives the generated WAV path. It may
    return None on success, or report failure by raising or returning False.
    """

    try:
        result = synthesize_wav(text, output_path, provider)

    except Exception as exc:
        return {
            "text": text,
            "speech": None,
            "speech_error": str(exc) or type(exc).__name__,
            "status": "synthesis_failed",
        }

    if play_audio:
        try:
            player = play_wav if playback is None else playback
            if player(result["path"]) is False:
                raise RuntimeError("Playback callback reported failure.")
        except Exception as exc:
            return {
                "text": text,
                "speech": result,
                "speech_error": str(exc) or type(exc).__name__,
                "status": "playback_failed",
            }

    return {
        "text": text,
        "speech": result,
        "speech_error": None,
        "status": "played" if play_audio else "audio_ready",
    }
