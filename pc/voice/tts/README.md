# Egyptian Arabic speech output

Run from the repository root using Python. Generate a synthetic tone without internet access or credentials:

```powershell
python -c "from pc.voice.tts import synthesize_wav; print(synthesize_wav('Robot audio preview', 'pc/voice/tts/generated/preview.wav', provider='fake'))"
```

On Windows, open the WAV file in your media player or play it with:

```powershell
python -c "import winsound; winsound.PlaySound('pc/voice/tts/generated/preview.wav', winsound.SND_FILENAME)"
```

The deterministic 440 Hz tone is a software test signal for the audio path. It does not contain spoken words or prove Egyptian Arabic pronunciation. The `generated/` directory is ignored by Git. No WAV, private recording, model or credential needs to be committed.

## Caption recovery: laptop-only fixture demo (#52)

Run from the repository root with Python 3.8 or newer. This test path uses only the Python standard library: no pip install, Azure SDK, credentials, network, speaker or microphone is needed. Use `-B` to avoid generating Python bytecode.

```powershell
python -B -m unittest discover -s pc/voice/tts -p "test_*.py" -v
python -B -m pc.voice.tts.demo_caption --case success
python -B -m pc.voice.tts.demo_caption --case synthesis-failure
python -B -m pc.voice.tts.demo_caption --case playback-failure
```

`success` synthesizes and validates the WAV, then uses a successful fake playback callback. It does not send audio to a physical device. Both failure flags preserve the exact original caption: synthesis-failure injects a backend exception and never plays anything; playback-failure generates a valid WAV and injects a callback returning `False`. Each command emits one JSON object and exits 0 because the injected outcome was handled. Inspect `status` rather than exit code to distinguish the fixture cases. ASCII Unicode escapes in console JSON decode back to the unchanged Arabic text.

The default reply is `reply-052-01`, caption `أهلاً بيك، أنا جاهز أساعدك.`, filename `reply-052-01.wav`. Use `--reply-id reply-052-02` for `الاتصال رجع، والعجل لسه واقف`. `fixtures/replies.json` binds each reply ID to its caption, WAV filename, PCM metadata and golden SHA-256 captured from the existing fake backend. WAVs are generated under `pc/voice/tts/generated/`; an optional `--output-dir` selects another local test directory. Filename/caption binding is asserted as metadata, including the exact text passed into the backend; a tone does not encode linguistic identity.

Tests open WAVs using standard-library `wave`, verify mono, 16-bit PCM at 16 kHz, nonempty complete frames, expected duration/frame count, non-silent audio and exact deterministic file hashes. They also check the filename, original caption, callback path, synthesis exceptions, playback exceptions, explicit playback failure, playback being skipped, and a failed new reply not exposing an older reply's audio.

## Integration return fields

Use the existing caption helper, now also exported by the package:

```python
from pc.voice.tts import reply_with_optional_speech

result = reply_with_optional_speech(
    caption, output_path, provider="fake",
    play_audio=True, playback=my_playback_callback,
)
```

The added `playback` parameter is optional and follows the existing parameters. It receives the validated WAV path string. Return `None` or `True` on success, raise an exception or return exactly `False` to report failure. Without injection, `play_audio=True` retains the existing `play_wav` behavior and its optional `simpleaudio` dependency. With `play_audio=False`, no playback callback runs.

| Field | Meaning |
| --- | --- |
| `text` | Original caption, unchanged for every outcome; always display it |
| `status` | `audio_ready`, `played`, `synthesis_failed` or `playback_failed` |
| `speech` | `{"path": "...", "latency_ms": number}` for validated generation; null on synthesis failure |
| `speech_error` | Null on success; an error string on failure |

`audio_ready` means a valid WAV exists but playback was not requested. `played` means the callback completed successfully; in the fixture demo the callback is fake, so this does not confirm audible playback. `synthesis_failed` means show the caption without audio. `playback_failed` also means show the caption, retaining the validated WAV metadata for inspection or an explicit later retry. The helper never retries automatically.

Existing `text`, `speech` and `speech_error` names are retained, with additive `status`. One intentional behavior change needs integration-owner review: playback failure now retains the valid `speech` metadata instead of discarding it. A non-null `speech` does not imply playback succeeded; check `status`. Synthesis failure still returns `speech=null`, even when an older WAV already exists at the requested path. The fake backend's waveform and atomic validation/replacement are unchanged.

## Azure Speech

Install the optional dependency in your project environment:

```powershell
python -m pip install azure-cognitiveservices-speech
```

Set `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` in your local environment. Keep the key out of Git. Pass `provider="azure"` explicitly to `synthesize_wav` when you want to send the text to Azure. The default voice is `ar-EG-SalmaNeural`, and you can set `AZURE_SPEECH_VOICE` to change it. For an Azure audition, try `أهلاً بيك` and `الاتصال رجع، والعجل لسه واقف`, and check pronunciation and the returned `latency_ms`.

Both providers return a path and the elapsed time. The adapter validates mono 16-bit PCM at 16 kHz before replacing the output file. For the demo, catch synthesis errors and keep the original text visible as a caption, or use `reply_with_optional_speech` from `pc.voice.tts.fake_backend` to get the caption and any speech error in one return value. Optional playback through that helper requires `simpleaudio`.

```powershell
python -B -m unittest discover -s pc/voice/tts -p "test_*.py" -v
```
