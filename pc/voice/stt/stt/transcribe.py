import time
from pathlib import Path

from .audio import TARGET_RATE, is_quiet, load_wav
from .backends import make_backend
from .errors import BackendError, STTError


def transcribe_wav(path, backend=None):
    """Turn a short WAV clip into text.

    Returns {"text": str, "latency_ms": int}. Text is "" when the clip is
    silent or the backend heard nothing; the caller decides what to do then
    (ask again, or fall back to typed input).

    Raises AudioInputError for bad files and BackendError when the backend
    is missing or crashes.

    latency_ms covers the whole call: reading, converting and transcribing.
    """
    if backend is None:
        backend = make_backend()

    start = time.perf_counter()
    samples, _info = load_wav(path)

    if is_quiet(samples):
        text = ""
    else:
        if hasattr(backend, "set_source"):
            backend.set_source(Path(path).name)
        try:
            text = backend.transcribe(samples, TARGET_RATE)
        except STTError:
            raise
        except Exception as e:
            raise BackendError(f"{getattr(backend, 'name', 'backend')} failed: {e}") from e
        if text is None:
            text = ""
        if not isinstance(text, str):
            raise BackendError(f"Backend returned {type(text).__name__}, expected str")
        text = text.strip()

    latency_ms = int(round((time.perf_counter() - start) * 1000))
    return {"text": text, "latency_ms": latency_ms}


def transcribe_or_type(path, backend=None, typed_fallback=False, input_fn=None):
    """Same as transcribe_wav, but when typed_fallback is on, any failure or
    empty result drops to typed input so the robot demo can keep going.

    Off by default: the integration owner turns it on (CLI flag
    --typed-fallback or STT_TYPED_FALLBACK=1).
    """
    reason = None
    if path is not None:
        try:
            result = transcribe_wav(path, backend=backend)
            if result["text"] or not typed_fallback:
                return result
            reason = "nothing was heard"
        except STTError as e:
            if not typed_fallback:
                raise
            reason = str(e)
    elif not typed_fallback:
        raise STTError("No audio given and typed fallback is off")

    if input_fn is None:
        input_fn = input
    prompt = "Type the command"
    if reason:
        prompt = f"Voice input failed ({reason}). Type the command"
    start = time.perf_counter()
    text = input_fn(prompt + ": ").strip()
    return {"text": text, "latency_ms": int(round((time.perf_counter() - start) * 1000))}
