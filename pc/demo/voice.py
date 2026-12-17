"""Local speech for the web rehearsal. Transcription is separate from explicit or hands-free submission."""

from collections import OrderedDict
from importlib.util import find_spec
from hashlib import sha256
from secrets import token_urlsafe
import sys
from threading import Lock

from pc.robot_voice.knowledge import ACTION_PHRASES
from pc.robot_voice.prepare_voice import DEFAULT
from pc.robot_voice.presentation import CARDS
from pc.robot_voice.speech import synthesize_wav

from .localhost import LocalServiceError


# Pair the Arabic and English prompts so language changes preserve the current topic.
PROMPTS = {
    "actions": ACTION_PHRASES[:-1],  # Stop is always in the header.
    "present": (
        ("قدم المشروع", "Present the project"),
        ("إنت مين؟", CARDS[0][0]),
        ("بتعمل إيه؟", CARDS[1][0]),
        ("بتفهم كلامي إزاي؟", CARDS[2][0]),
        ("بتشتغل من غير نت؟", CARDS[3][0]),
        ("لو الاتصال قطع؟", CARDS[4][0]),
        ("بتجاوب إزاي؟", CARDS[6][0]),
        ("فين الذكاء الاصطناعي؟", "Where is the AI?"),
    ),
    "project": (
        ("ليه المحاكي؟", CARDS[7][0]),
        ("بتتحرك بجد؟", CARDS[5][0]),
        ("ألوان الروبوت إيه؟", "What colors are you?"),
        ("كام قطعة؟", "How many parts do you print?"),
        ("كام بوردة؟", "Which boards are used?"),
        ("بتقيس المسافة إزاي؟", "Which distance sensor do you use?"),
        ("وظيفة الكاميرا إيه؟", "What does the camera do?"),
        ("صوتك منين؟", "Where does your voice come from?"),
    ),
}

# Vocabulary hints for short Egyptian Arabic clips.
AR_ACTIONS = "حرك يدك. ابتسم. سلم علينا. فكر. استغرب. انتبه. ازعل. ارجع لطبيعتك. قدم المشروع."
AR_QUESTIONS = "إنت مين؟ حرك يدك. إيه ألوان الروبوت؟ كام قطعة؟ قدّم المشروع."
SAMPLE_RATE = 16000
MAX_PCM_BYTES = SAMPLE_RATE * 2 * 8


class Voice:
    def __init__(self, root=DEFAULT):
        self.root = root
        self.playback = (root / "presentation").is_dir() or (
            sys.platform == "win32" and (root / "kokoro").is_dir()
        )
        self.microphone = bool(
            sys.platform == "win32"
            and (root / "whisper" / "model.bin").is_file()
            and find_spec("faster_whisper")
        )
        self._whisper = None
        self._recognition_lock = Lock()
        self._synthesis_lock = Lock()
        self._reply_lock = Lock()
        self._replies = OrderedDict()

    def options(self):
        speaker = "Hoda"
        if (self.root / "yasmin-replies" / "ready").is_file():
            speaker = "Yasmin from VoiceTut"
        elif (self.root / "kemetone-replies" / "ready").is_file():
            speaker = "KemeTone"
        voices = f"Kokoro Heart speaks English. {speaker} speaks Egyptian Arabic."
        return {"microphone": self.microphone, "playback": self.playback, "prompts": PROMPTS,
                "voices": voices if self.playback else ""}

    def remember(self, reply):
        # The audio endpoint may only read back a recent answer issued by this server.
        token = token_urlsafe(18)
        with self._reply_lock:
            self._replies[token] = reply
            if len(self._replies) > 128:
                self._replies.popitem(last=False)
        return token

    def audio(self, token):
        with self._reply_lock:
            reply = self._replies.get(token) if isinstance(token, str) else None
        if not reply:
            raise ValueError("This reply has expired. Ask the question again.")
        try:
            for name in ("yasmin-replies", "kemetone-replies"):
                cache = self.root / name
                clip = cache / (sha256(reply.encode()).hexdigest() + ".wav")
                if (cache / "ready").is_file() and clip.is_file():
                    return clip.read_bytes()
            with self._synthesis_lock:
                return synthesize_wav(reply, self.root)
        except Exception as exc:
            raise LocalServiceError("Local voice unavailable. The caption is still here.") from exc

    def transcribe(self, pcm, language, group="actions"):
        if group not in PROMPTS:
            raise ValueError("Unknown prompt group.")
        if language not in ("ar", "en", "auto") or not 0 < len(pcm) <= MAX_PCM_BYTES or len(pcm) % 2:
            raise ValueError("Send up to eight seconds of 16 kHz mono PCM.")
        if not self.microphone:
            raise LocalServiceError("Local Whisper is unavailable. You can still type.")
        try:
            import numpy as np

            clip = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768
            if len(clip) < SAMPLE_RATE // 5 or np.max(np.abs(clip)) < 0.003:
                return ""
            with self._recognition_lock:
                if self._whisper is None:
                    from pc.robot_voice.__main__ import load_speech

                    _, self._whisper = load_speech(self.root, typed=False)
                if language == "auto":
                    # Restrict detection to the two supported languages, including short commands.
                    _, _, scores = self._whisper.detect_language(audio=clip)
                    language = max(("ar", "en"), key=lambda code: dict(scores).get(code, 0))
                context = AR_ACTIONS if group == "actions" else AR_QUESTIONS
                segments, _ = self._whisper.transcribe(
                    clip, language=language, vad_filter=True, beam_size=4,
                    initial_prompt=context if language == "ar" else None,
                    condition_on_previous_text=False,
                    vad_parameters={"min_silence_duration_ms": 450, "speech_pad_ms": 200},
                )
                return " ".join(segment.text.strip() for segment in segments).strip()
        except Exception as exc:
            raise LocalServiceError("Whisper could not transcribe this clip. Try again or type.") from exc
