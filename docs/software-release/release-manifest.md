# ARC v1.0.0

Download the [GitHub release](https://github.com/zoghby-ctrl/AI-Mobile-Robot/releases/tag/v1.0.0). Extract a ZIP before running any commands.

| File | Contents |
| --- | --- |
| ARC-1.0.0-demo.zip | Local browser simulator, bilingual prompts, fonts and 3D model. Requires Python 3.11+ and a browser. |
| ARC-1.0.0-hardware.zip | ESP32 and Uno sketches, camera firmware, wiring references, CAD and print files. |
| Source code (ZIP or tar.gz) | Full repository at the release tag, including optional voice tools, protocols, tests and build scripts. |
| SHA256SUMS.txt | SHA-256 checksums for the two ARC packages. |

For the demo, run `python -m pc.demo --open` from the extracted directory. Windows users can open `Start-demo.cmd`. Type **Move your hand** or **حرك يدك**. Use Ctrl+C to close the server.

## Verify downloads

Save both ARC archives and the checksum file together. On Linux run `sha256sum -c SHA256SUMS.txt`. On Windows run `Get-FileHash ARC-1.0.0-*.zip -Algorithm SHA256` and compare each value with the corresponding line.

## Required checks

From the full source directory, run these hardware-free checks with Python 3.11 or newer.

```sh
python tools/preflight/check.py
python -m pc.demo_scenarios.validate
python pc/qa/blackbox_check.py --use-fixture
```

For the [strict regression suite](../../pc/qa/final_round/README.md), use a clean Git checkout of the tag.

## Hardware limitations

The wheels reversed unexpectedly on USB loss. Keep battery, charger, motor and servo power disconnected. Leave the damaged ultrasonic sensor disconnected. Use the [stationary configuration](../hardware/SHOWCASE.md). The hardware files are engineering references. Host tests do not establish physical safety, electrical performance or fit.

Optional speech models, recordings, credentials and toolchains are excluded. See the [license](../../LICENSE) and the notices shipped with the fonts and camera code.
