# [ECU Robot Lab on Cloudflare](https://ecu-robot-lab.zoghby2007.workers.dev/)

Choose **Start talking** and allow the microphone. Say **حرك يدك**, wait for **Listening**, then ask “What does the camera do?” You can also select **Project → Camera**. The model zooms to the ESP32-CAM lens and explains how the separate camera board streams video. **3D** restores the full model.

## Parts and Egyptian voices

**Parts** opens an 18-stop tour of the orange, white and black robot. Choose **AR** or **EN** and **Play tour**. Select a part, then **Locate** to see where it fits.

[Yasmin from VoiceTut](https://huggingface.co/mohammedaly22/VoiceTut-TTS) speaks all 33 Egyptian Arabic responses and 18 tour stops. Try **سلم علينا**, **حرك يدك**, **ابتسم** or **قدم المشروع**. The [comparison](https://ecu-robot-lab.zoghby2007.workers.dev/#voices) keeps both A/B examples. KemeTone is B.

Download [PowerPoint with 3D models](https://ecu-robot-lab.zoghby2007.workers.dev/ECU-Robot-Lab-3D.pptx) or the [animated backup](https://ecu-robot-lab.zoghby2007.workers.dev/ECU-Robot-Lab-Animated.pptx). Open Slide Show and click the speaker on each slide to hear Yasmin. Both files work offline.

## How speech works

The browser detects a pause, then sends up to eight seconds of mono audio to the Worker. [Cloudflare Whisper](https://developers.cloudflare.com/workers-ai/models/whisper-large-v3-turbo/) transcribes the clip. The Worker retries short utterances in Arabic if automatic detection returns an unexpected language. It has a per-IP limit of 15 requests per minute. The app does not write clips or transcripts to storage. Allow for network delay and listen for the reply before continuing.

Each browser tab handles its own simulator and selects a prepared answer. The public version has no connection to the physical robot or its camera. It needs internet access. The [local version](../README.md) can use offline speech and semantic search for English questions.

## Test without models

From the repository root, run `python -m pc.demo.site.check` with Python 3.11+ and Node.js 24. It builds the public assets in a temporary directory with silent WAV fixtures, exercises bilingual prompts and link recovery, and tests the Worker with a fake transcription service. It leaves the deployable folder untouched.

## Build and deploy

Run from the repository root. Set `ECU_VOICE_HOME` to the [local voice installation](../../robot_voice/README.md). The build uses that installation for Kokoro Heart. It reads 24 kHz WAV files named by the SHA-256 of each caption. It only publishes selected web assets and prepared clips.

For Egyptian Arabic, put the reviewed mono 24 kHz PCM16 recordings in ECU_VOICE_HOME/yasmin-replies. Use the lowercase SHA-256 of the exact UTF-8 text plus the .wav extension. Include PUBLIC_AR and AR in catalog.py, the Arabic strings in web/hardware.mjs and the portable captions in render_tour.py. Add a file named ready for the laptop app after checking the recordings.

~~~powershell
$clips = Join-Path $env:ECU_VOICE_HOME "prototype-build"
python -m pc.demo.site.render_tour $clips ar
& "$env:ECU_VOICE_HOME\venv\Scripts\python.exe" -m pc.demo.site.render_tour $clips en
& "$env:ECU_VOICE_HOME\venv\Scripts\python.exe" -m pc.demo.site.build --tour $clips --comparison "$env:ECU_VOICE_HOME\VoiceTut\samples" --slides "$env:ECU_VOICE_HOME\PowerPoint\download"
node --test pc/demo/site/site.test.mjs
~~~

After the tests pass, deploy with the Cloudflare account that owns the Worker and has Workers AI enabled.

```powershell
npx wrangler deploy --config pc/demo/site/wrangler.jsonc
```

The generated public folder is `build/robot-public`. The model files, local Python service and mechanical source files remain outside it.

The optional --comparison directory contains ar-yasmin_greeting.wav, ar-keme_greeting.wav, ar-yasmin_mic.wav and ar-keme_mic.wav. The portable builder accepts this option too. The optional --slides directory supplies ECU-Robot-Lab-3D.pptx and ECU-Robot-Lab-Animated.pptx for download from Settings.
