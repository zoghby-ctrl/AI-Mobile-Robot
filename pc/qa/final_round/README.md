# Offline release regression

Run the suite in a clean Git checkout to capture the exact commit and observed results. For the quick demo on an extracted archive, use the [three laptop checks](../../../docs/software-release/release-manifest.md#required-checks) instead. An archive has no Git history, so the checkout check will be pending.

## Prepare the test environment

Use Python 3.11+, Git, Node.js 24 with npm, CMake and a C++17 compiler. The [release manifest](../../../docs/software-release/release-manifest.md) lists tested versions. From the repository root, activate a virtual environment and prepare the dependencies once before going offline.

```sh
python -m pip install -r pc/voice/stt/requirements.txt -r pc/vision/requirements-opencv.txt
npm ci --prefix protocols --no-audit --no-fund --ignore-scripts
```

The speech and intent checks use NumPy and pytest. OpenCV adds optional vision coverage. On a headless machine, install `opencv-python-headless` in place of `opencv-python`. The protocol tests need the locked Ajv package. The runner itself never installs dependencies or downloads models.

## Run and read the report

```sh
python pc/qa/final_round/run_final_regression.py --strict
```

Reports appear in `pc/qa/final_round/reports/final-regression-*/` as `report.md` and `report.json`. Inspect the command, observed output and reproduction steps for any failure. The folder is ignored by Git. Review local paths before sharing a report. The [workflow](../../../.github/workflows/offline-regression.yml) also saves both files as the `offline-regression` artifact.

- **PASS** means the observed output matched the case. A deliberately invalid timeline must be rejected.
- **FAIL** makes the run exit with code 1.
- **PENDING** identifies unavailable checks. With `--strict` any pending case also returns 1. A fully successful run returns 0.

Use `--out DIR` for a different report location. For development, `--allow-dirty` marks verification of a clean checkout pending. `--skip-live` skips extra HTTP scenarios and leaves them pending. Individual module tests may still bind loopback ports.

## Coverage

| Area | Checks |
| --- | --- |
| Startup and packaging | Git revision, startup check, 3D assets, print manifest, voice console and runner tests |
| Browser services | Eight built-in scenarios, Stop, ambiguous text, timeout, outage, watchdog and reconnect against a standalone simulator |
| Hosted demo and microphone | Temporary public build with synthetic clips, Worker responses, both prompt languages, heartbeat expiry and microphone turn taking |
| Protocol and telemetry | Node contract and audit tests, simulated USB, valid dashboard ranges, sample and live states, vision loss and recovery |
| Speech and language | Intent, offline Q&A, generated audio, captions, synthesis and playback failures |
| C++ host | Drive stop behavior, expression sheet, six PBM sequences, blink transition and gesture timeline |

Use [the typed walkthrough](../../../docs/software-release/README.md#typed-demo-walkthrough) to check visuals. The regression uses local HTTP and generated data. Hardware, live model quality and browser appearance require separate checks.
