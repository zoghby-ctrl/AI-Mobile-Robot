# Speech to text (pc/voice/stt)

Turns a short WAV clip, or an optional laptop mic recording, into text that
goes into the same intent parser as typed input.

```python
from stt import transcribe_wav

transcribe_wav("command.wav")
# {"text": "لف يمين", "latency_ms": 412}
```

- `text`: what was heard, stripped. Empty string if the clip was silent or nothing was recognised.
- `latency_ms`: time for the whole call (read + convert + transcribe).
- Raises `AudioInputError` for a bad file and `BackendError` when the backend is missing or crashes. Both subclass `STTError`, and each message says what went wrong in one line.

## Layout

```
stt/
  transcribe.py   transcribe_wav(), transcribe_or_type()
  audio.py        WAV loading, conversion to 16 kHz mono int16, silence check
  backends.py     FakeBackend, WhisperBackend, make_backend()
  examples.py     Egyptian Arabic example commands (text only)
  record.py       optional mic recording (sounddevice)
  __main__.py     command line
scripts/make_fixtures.py   generates synthetic test WAVs
tests/test_transcribe.py
```

## Quick start (no model, no mic)

```bash
cd pc/voice/stt
pip install -r requirements.txt
python -m pytest -q
python scripts/make_fixtures.py
python -m stt transcribe fixtures/generated/turn_right.wav
```

This runs fully offline with the fake backend (the default).

## Rehearse transcript review and typed recovery

From the repository root, generate the local fixtures and run the named cases. Install the dependencies in `pc/voice/stt/requirements.txt` once.

```shell
python pc/voice/stt/scripts/make_fixtures.py
python -m pytest pc/voice/stt/tests/test_transcribe.py -k rehearsal -v
python -m pc.demo --wav-input pc/voice/stt/fixtures/generated/simulator_question.wav
```

The fake backend (the default) maps each tone's filename to a transcript. The terminal demo displays it for review. Press Enter to submit it, or type a replacement to submit that text instead.

| Fixture | Source | Expected review or recovery |
| --- | --- | --- |
| `stop.wav` | Generated 16 kHz mono PCM tone | Review `اقف`. The replacement test submits a question in its place. |
| `simulator_question.wav` | Generated 16 kHz mono PCM tone | Review `المحاكي بيوضح إيه؟`. Enter accepts the question. |
| `quiet.wav` | Seeded noise below the silence threshold | Empty transcript. The adapter prompts for typing because nothing was heard. |
| `not_audio.wav` | Plain text with a WAV filename | The adapter reports corrupt audio and prompts for typing. |
| `stop.wav` with an injected backend error | Valid tone with a failing fake backend | The prompt includes the injected error and accepts typed input. |

The recovery tests supply `ابتسم` through the input callback. Each result contains the reviewed or typed text and a nonnegative latency in milliseconds.

## Audio format

The exchange format is **mono, 16-bit PCM, 16 kHz WAV**. Other uncompressed
PCM WAVs are converted on load:

| Input | What happens |
|---|---|
| stereo / multi-channel | channels averaged to mono |
| 8, 24, 32-bit integer | scaled to 16-bit |
| any other sample rate | linear interpolation to 16 kHz |
| MP3, OGG, float WAV, non-audio | `AudioInputError` |
| empty file / no frames | `AudioInputError` |
| longer than 15 s | `AudioInputError` |

To convert something else first: `ffmpeg -i in.m4a -ac 1 -ar 16000 -sample_fmt s16 out.wav`

A clip whose RMS level is below about -50 dBFS is treated as silence. It
returns `text: ""` without calling the backend.

## Backends

Pick with `--backend` or the `STT_BACKEND` environment variable. Default is `fake`.

**fake** returns the sentence mapped to the file name in `stt/examples.py`.
It needs nothing installed. For tests, inject your own:

```python
from stt import FakeBackend, transcribe_wav
transcribe_wav("x.wav", backend=FakeBackend(default="اقف"))
FakeBackend(fail_with=RuntimeError("boom"))   # simulate a backend crash
```

**whisper** uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
locally on CPU with language forced to Arabic. To try it:

```bash
pip install -r requirements-real.txt
export STT_BACKEND=whisper
export STT_WHISPER_MODEL=small          # tiny / base / small / medium
export STT_MODEL_DIR=./models           # git-ignored
python -m stt transcribe fixtures/generated/stop.wav
```

The first run downloads the model into `STT_MODEL_DIR` (small is roughly
500 MB). After that it works offline. `small` is a reasonable start for
Egyptian Arabic on a laptop. Use `medium` if accuracy is poor and speed is
acceptable. The synthetic fixtures are tones, so whisper will return
nothing useful for them. Test it with your own recordings.

Any other engine just needs an object with `name` and
`transcribe(samples, sample_rate) -> str`.

## Mic recording (optional)

```bash
pip install -r requirements-real.txt
python -m stt record --seconds 4 --backend whisper
```

Recordings go to `recordings/`, which is git-ignored. Keep them local.

## Typed-input fallback

Off by default. The integration owner can turn it on with `--typed-fallback`
or `STT_TYPED_FALLBACK=1`, or in code:

```python
from stt import transcribe_or_type
transcribe_or_type(path, typed_fallback=True)
```

If the file is bad, the backend fails or nothing is heard, it asks for typed
text instead. The return value has the same shape either way, so the intent
parser doesn't care which path was used.

## Egyptian Arabic examples

| File | Text | Meaning |
|---|---|---|
| go_forward.wav | امشي لقدام | move forward |
| go_back.wav | ارجع لورا | move backward |
| turn_right.wav | لف يمين | turn right |
| turn_left.wav | لف شمال | turn left |
| stop.wav | اقف | stop |
| go_kitchen.wav | روح المطبخ | go to the kitchen |
| come_here.wav | تعالى هنا | come here |
| simulator_question.wav | المحاكي بيوضح إيه؟ | what does the simulator demonstrate? |
| slow_down.wav | هدي السرعة شوية | slow down a bit |

## Not in Git

Model weights (`models/`), recordings (`recordings/`), generated fixtures
(`fixtures/generated/`) and any keys. See `.gitignore`.
