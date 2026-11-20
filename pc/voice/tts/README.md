# Egyptian Arabic speech output

Run from the repository root using Python. Generate a synthetic tone without internet access or credentials:

```powershell
python -c "from pc.voice.tts import synthesize_wav; print(synthesize_wav('Robot audio preview', 'pc/voice/tts/generated/preview.wav', provider='fake'))"
```

On Windows, open the WAV file in your media player or play it with:

```powershell
python -c "import winsound; winsound.PlaySound('pc/voice/tts/generated/preview.wav', winsound.SND_FILENAME)"
```

The tone checks the audio path. It does not contain spoken words. The `generated/` directory is ignored by Git.

## Azure Speech

Install the optional dependency in your project environment:

```powershell
python -m pip install azure-cognitiveservices-speech
```

Set `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` in your local environment. Keep the key out of Git. Pass `provider="azure"` explicitly to `synthesize_wav` when you want to send the text to Azure. The default voice is `ar-EG-SalmaNeural`, and you can set `AZURE_SPEECH_VOICE` to change it. For an Azure audition, try `أهلاً بيك` and `الاتصال رجع، والعجل لسه واقف`, and check pronunciation and the returned `latency_ms`.

Both providers return a path and the elapsed time. The adapter validates mono 16-bit PCM at 16 kHz before replacing the output file. For the demo, catch synthesis errors and keep the original text visible as a caption, or use `reply_with_optional_speech` from `pc.voice.tts.fake_backend` to get the caption and any speech error in one return value. Optional playback through that helper requires `simpleaudio`.

```powershell
python -m pytest -q pc/voice/tts
```
