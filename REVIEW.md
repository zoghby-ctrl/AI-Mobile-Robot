# Caption recovery for the final laptop demo

Closes #52

The existing helper retained a caption on errors but did not identify whether synthesis or playback failed. Add an optional injected playback callback and the statuses `audio_ready`, `played`, `synthesis_failed` and `playback_failed`. Always return the original caption as `text`. On synthesis failure, return no speech metadata; on playback failure, retain the already validated WAV metadata for inspection or an explicit retry.

Reuse the supplied `FakeBackend`, `synthesize_wav`, WAV validator and caption helper. The waveform generator and atomic file replacement are unchanged. Add two Egyptian Arabic reply fixtures with filenames, PCM metadata and golden WAV hashes, plus an offline demo entry point for successful fake playback and each injected failure. The tone is a software test signal, not spoken Arabic. No new dependency, real device, network service or shared-module change is required.

## Verification performed on 30 November 2026

Run from the repository root. In this environment the interpreter was:

```powershell
$python = 'C:\Users\hp\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
```

The source baseline passed its existing checks before modification:

```powershell
& $python -B -m unittest pc.voice.tts.test_fake_backend -v
```

```text
Ran 6 tests in 0.152s
OK
```

The final tests use standard-library `unittest`, `wave` and mocks:

```powershell
& $python -B -m unittest discover -s pc/voice/tts -p 'test_*.py' -v
```

```text
Ran 17 tests in 0.829s
OK
```

Exact entry-point commands exercised:

```powershell
& $python -B -m pc.voice.tts.demo_caption --case success
& $python -B -m pc.voice.tts.demo_caption --case synthesis-failure
& $python -B -m pc.voice.tts.demo_caption --case playback-failure
& $python -B -m pc.voice.tts.demo_caption --case success --reply-id reply-052-02
```

All commands exited 0. Statuses were `played`, `synthesis_failed`, `playback_failed`, and `played`, respectively. Each response retained its fixture's exact original caption. Synthesis failure returned `speech=null` and `SynthesisFailure TTS backend failed: Injected synthesis failure`. Playback failure returned a validated WAV path and `Playback callback reported failure.` Full command argument lists and stdout, including the observed paths and timings, are saved locally in ignored `generated/demo-results.json`.

Both generated files were independently opened with `wave` and checked against their golden SHA-256 values:

| Filename | PCM format | Frames |
| --- | --- | --- |
| `reply-052-01.wav` | 16000 Hz, mono, 16 bit, uncompressed | 17280 |
| `reply-052-02.wav` | 16000 Hz, mono, 16 bit, uncompressed | 17920 |

The tests additionally cover explicit callback `False`, callback exceptions, successful callbacks returning None, skipped playback, default playback via mocks, malformed backend output, and avoiding reuse of an older reply's WAV when a new synthesis fails. WAVs and run artifacts remain under ignored `generated/`; no private audio, model weights or keys are included.

## Diff and review decisions

Modified: `.gitignore`, `__init__.py`, `fake_backend.py`, `README.md`. Added: `demo_caption.py`, `fixtures/replies.json`, `test_caption_recovery.py`, and this review note. The original `test_fake_backend.py` is unchanged. All work stays under `pc/voice/tts/`; downloaded sources and STT files were read-only.

Ask the integration owner and lead to review the additive `status` field and intentional preservation of `speech` metadata on playback failure. A non-null speech field is not evidence that playback succeeded. Callback success is completion without an exception or explicit False; asynchronous playback implementations must adapt their completion/failure reporting before returning. No automatic retries or speaker checks are introduced. Golden tone hashes verify the existing backend, not Arabic pronunciation or audible playback.

Source baseline: the supplied `Downloads/AI-Mobile-Robot-main/AI-Mobile-Robot-main/pc/voice/tts` files, rather than a verified latest-main Git checkout. This local workspace has no commits or remote. No branch, commit, push, PR or review request was created, respecting the user's restriction on Git write/network operations. In the real checkout, use `feat/52-caption-recovery`, reconcile with latest main, include `Closes #52`, and request lead review before merge. The tests here were run locally against the supplied backend; physical and real-provider checks are deferred.

Deadline: Sunday, 6 December 2026 at 20:00 Cairo time.
