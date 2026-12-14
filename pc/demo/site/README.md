# [ECU Robot Lab on Cloudflare](https://ecu-robot-lab.zoghby2007.workers.dev/)

Choose **Start talking** and allow the microphone. Say **حرك يدك**, wait for **Listening**, then ask “What does the camera do?” You can also select **Project → Camera**. The model zooms to the ESP32-CAM lens and explains how the separate camera board streams video. **3D** restores the full model.

## How speech works

The browser detects a pause, then sends up to eight seconds of mono audio to the Worker. [Cloudflare Whisper](https://developers.cloudflare.com/workers-ai/models/whisper-large-v3-turbo/) transcribes the clip. The Worker retries short utterances in Arabic if automatic detection returns an unexpected language. It has a per-IP limit of 15 requests per minute. The app does not write clips or transcripts to storage. Allow for network delay and listen for the reply before continuing.

Each browser tab handles its own simulator and selects a prepared answer. The public version has no connection to the physical robot or its camera. It needs internet access. The [local version](../README.md) can use offline speech and semantic search for English questions.

## Test without models

From the repository root, run `python -m pc.demo.site.check` with Python 3.11+ and Node.js 24. It builds the public assets in a temporary directory with silent WAV fixtures, exercises bilingual prompts and link recovery, and tests the Worker with a fake transcription service. It leaves the deployable folder untouched.

## Build and deploy

Run from the repository root. Set `ECU_VOICE_HOME` to the [local voice installation](../../robot_voice/README.md). The build uses that installation for Kokoro Heart. It reads 24 kHz WAV files named by the SHA-256 of each caption. It only publishes selected web assets and prepared clips.

For Egyptian Arabic, place the reviewed [KemeTone files](https://huggingface.co/Rabe3/kemetone/tree/9d65fab8cd71bc31a248e53bd18fe94941753aa6) under `$env:ECU_VOICE_HOME\kemetone`. The renderer needs the configuration, weights, voice and Egyptian pronunciation code. Use a separate Python environment in that folder with PyTorch, NumPy, SoundFile, Kokoro 0.9.4 and Transformers 4.57.6. The renderer checks the model weights and skips existing clips. To change the pronunciation without changing a caption, move the corresponding cached clip out of `kemetone-replies` first.

```powershell
& "$env:ECU_VOICE_HOME\kemetone\.venv\Scripts\python.exe" -m pc.demo.site.render_egyptian
& "$env:ECU_VOICE_HOME\venv\Scripts\python.exe" -m pc.demo.site.build
node --test pc/demo/site/site.test.mjs
```

After the tests pass, deploy with the Cloudflare account that owns the Worker and has Workers AI enabled.

```powershell
npx wrangler deploy --config pc/demo/site/wrangler.jsonc
```

The generated public folder is `build/robot-public`. The model files, local Python service and mechanical source files remain outside it.
