"""Local neural English speech and Windows OneCore voices."""

from functools import lru_cache
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import wave

from .prepare_voice import prepare
from .knowledge import SPOKEN
from .identity import GREETING, spoken_name


@lru_cache(maxsize=1)
def greeting_audio():
    """Cache the fixed greeting only. Never cache a visitor's audio here."""
    return synthesize_wav(spoken_name(GREETING))


def language(text: str) -> str:
    return "ar" if re.search(r"[\u0621-\u064a]", text) else "en"


# SAPI's XML parser must never interpret a model reply as markup.
_SYNTHESIZE = r"""
$ErrorActionPreference = 'Stop'
$request = [Console]::In.ReadToEnd() | ConvertFrom-Json
$root = 'HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices\Tokens'
$token = New-Object -ComObject SAPI.SpObjectToken
$token.SetId("$root\$($request.voice)")
$speaker = New-Object -ComObject SAPI.SpVoice
$speaker.Voice = $token
$stream = New-Object -ComObject SAPI.SpMemoryStream
$format = New-Object -ComObject SAPI.SpAudioFormat
$format.Type = 22  # SAFT22kHz16BitMono
$stream.Format = $format
$speaker.AudioOutputStream = $stream
[void]$speaker.Speak($request.text, 16)  # SPF_IS_NOT_XML
$data = $stream.GetData()
[Console]::OpenStandardOutput().Write($data, 0, $data.Length)
"""


@lru_cache(maxsize=1)
def _english_engine(assets: Path):
    import onnxruntime as ort
    from kokoro_onnx import Kokoro

    prepare(assets, check=True, group_only="kokoro")
    folder = assets / "kokoro"
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = 2
    settings.enable_cpu_mem_arena = False
    session = ort.InferenceSession(
        str(folder / "kokoro-v1.0.int8.onnx"),
        settings,
        providers=["CPUExecutionProvider"],
    )
    return Kokoro.from_session(session, str(folder / "voices-v1.0.bin"))


def pcm_to_wav(pcm: bytes, rate: int) -> bytes:
    wav = BytesIO()
    with wave.open(wav, "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(pcm)
    return wav.getvalue()


def voice_reply(text: str, assets: Path) -> bytes:
    """Prefer a prepared Egyptian reply on the USB device as in the browser."""
    if language(text) == "ar":
        for name in ("yasmin-replies", "kemetone-replies"):
            cache = assets / name
            clip = cache / (hashlib.sha256(text.encode()).hexdigest() + ".wav")
            if (cache / "ready").is_file() and clip.is_file():
                return clip.read_bytes()
    return synthesize_wav(text, assets)


def synthesize_wav(text: str, assets: Path | None = None) -> bytes:
    if assets is not None and text in SPOKEN:
        cached = (
            assets
            / "presentation"
            / (hashlib.sha256(text.encode()).hexdigest() + ".wav")
        )
        try:
            data = cached.read_bytes()
            with wave.open(BytesIO(data)) as wav:
                if (
                    wav.getparams()[:3]
                    == (1, 2, 22050 if language(text) == "ar" else 24000)
                    and wav.getnframes()
                    and len(wav.readframes(wav.getnframes())) == 2 * wav.getnframes()
                ):
                    return data
        except (OSError, EOFError, wave.Error):
            pass
    if assets is not None and language(text) == "en":
        try:
            audio, rate = _english_engine(assets).create(
                text, voice="af_heart", lang="en-us"
            )
            if not audio.size:
                raise ValueError("Empty speech")
            return pcm_to_wav((audio.clip(-1, 1) * 32767).astype("<i2").tobytes(), rate)
        except Exception as error:
            # Optional native runtimes have their own error classes.
            print(
                f"Kokoro unavailable ({type(error).__name__}). Using Windows English."
            )
    return _windows_voice(text)


def _windows_voice(text: str) -> bytes:
    arabic = language(text) == "ar"
    voice = "MSTTS_V110_arEG_Hoda" if arabic else "MSTTS_V110_enUS_ZiraM"
    powershell = (
        Path(os.environ["SystemRoot"])
        / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    try:
        result = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command", _SYNTHESIZE],
            input=json.dumps({"voice": voice, "text": text}).encode("ascii"),
            capture_output=True,
            timeout=20,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError("Windows speech synthesis unavailable.") from error
    if result.returncode or not result.stdout:
        name = "Arabic (Egypt) Hoda" if arabic else "English (US) Zira"
        raise RuntimeError(f"Check the Windows speech pack for {name}.")
    return pcm_to_wav(result.stdout, 22050)
