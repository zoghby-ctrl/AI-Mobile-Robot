# Vision and navigation

For the physical ESP32-CAM, see [Robot Vision offline browser viewer](Robot-Vision.md) for live video, detection and enrollment.

Own the camera stream client, OpenCV pipeline, selected detections/tracking, confidence reporting, and optional mapping integration. Start with a stable person/marker detection demo; keep detections timestamped and expire stale results.

## Laptop camera preview (issue #28)

Shows what the laptop would see from the robot camera **without any hardware**,
and reports whether frames are arriving, how old they are, and the FPS.
Vision runs independently of motion: this module sends no movement commands,
opens no connection to the robot, and contains no navigation or camera firmware.

Requires Python 3.10+. The default demo uses only the standard library.

### Run it (no camera needed)

From the repository root:

```bash
python -m pc.vision                              # synthetic frames, 10 s
python -m pc.vision --ascii                      # also draw a small ASCII preview
python -m pc.vision --scenario stale --freeze-after 3   # camera "hangs" after 3 s
python -m pc.vision --scenario missing           # no camera at all
python -m pc.vision --scenario recovery --freeze-after 1 --duration 4
python -m pc.vision --duration 0                 # run until Ctrl-C
```

#### What you should see

One status line every 0.5 s (`--print-every`):

```
[OK]     src=synthetic(scenario=ok) age=0.030s fps=15.8 frames=8 marker=(28.5,21.5) area=256
[STALE]  src=synthetic(scenario=stale) age=1.563s fps=3.5 frames=15 marker=n/a | no new frame for 1.56s (limit 1.00s)
[ABSENT] src=synthetic(scenario=missing) age=n/a fps=0.0 frames=0 marker=n/a | source unavailable: synthetic scenario 'missing': no camera
```

`--scenario stale` prints `[OK]` lines for the first seconds, then `[STALE]`
lines with `age` growing and `fps` falling to 0.0. `--scenario missing` prints
`[ABSENT]` immediately. Both are reproducible, since they need no real camera.

`--scenario recovery` pauses the synthetic feed after `--freeze-after` seconds.
The pause lasts the stale threshold plus two reporting intervals. Watch for
`[OK]`, then `[STALE]` with `marker=n/a`, then a fresh `[OK]` with a new position.

### Stale-frame behavior

| Status | When | `age` | `fps` | `marker` |
|---|---|---|---|---|
| `OK` | newest frame is no older than the limit | seconds since that frame | frames in last 2 s / 2 s | latest detection (or `n/a` if none found) |
| `STALE` | source is available but newest frame is **older than the limit** | keeps growing | decays to 0 | **always `n/a`**: an old position is never reported as current |
| `ABSENT` | source unavailable, or no frame received yet | `n/a` | 0.0 | `n/a` |

- Limit: `--stale-after SEC`, else env `VISION_STALE_AFTER_S`, else **1.0 s**.
- Age is measured when the status line is printed, so it grows even if no frames arrive.
- FPS reads low for the first 0.5 s while warming up (the divisor is floored).
- `--ascii` and the window dim or skip the picture when the status is not `OK`.
- Consumers must treat `STALE` and `ABSENT` as "no usable image". Nothing here
  moves the robot, so no stop command is sent; any future consumer of this
  status owns its own safe behavior.

### Sources

| `--source` | What | Needs |
|---|---|---|
| `synthetic` (default) | generated gradient with one bouncing bright square | nothing |
| `clip` | a local video file: `--clip PATH` (loops) | OpenCV |
| `webcam` | explicitly selected laptop webcam: `--webcam-index 0` | OpenCV |
| `url` | **placeholder** for a future ESP32-CAM adapter; stores the URL, opens no connection, always reports `ABSENT` | nothing |

Clips and webcams are never selected automatically. Nothing is recorded or
written to disk. Do not commit clips (`recordings/` and private media are
git-ignored; use the synthetic source for fixtures).

OpenCV is optional and local to this module:

```bash
pip install -r pc/vision/requirements-opencv.txt
python -m pc.vision --source clip --clip path/to/clip.mp4
python -m pc.vision --source webcam --window      # q closes the window
```

If OpenCV is missing, the clip/file is missing, or the webcam cannot be opened,
the preview prints an `ABSENT` line with the reason; it does not crash.
`--window` needs a GUI build of OpenCV and a display; otherwise it prints
"window disabled" and carries on with status lines.

### Configuration (hardware endpoints)

| Setting | Flag | Env var | Default |
|---|---|---|---|
| Camera URL (future adapter) | `--camera-url` | `VISION_CAMERA_URL` | unset |
| Stale limit (seconds) | `--stale-after` | `VISION_STALE_AFTER_S` | `1.0` |

Flags override env vars. URLs are printed with credentials and query strings
hidden (`http://***@host/stream?***`). `ROBOT_HOST`/`ROBOT_PORT` are
deliberately not used. Keep real endpoints and keys in `.env`, never in Git.

### Marker detection

`marker.py` finds the centroid of pixels brighter than 200 (needs at least 16).
It assumes one bright blob on a darker background, as the synthetic source
draws. It is a demo detector, not a tracker, and is not tuned for real camera
images.

### Tests

```bash
python -m unittest discover -s pc/vision/tests -t . -v
```

Standard library only; a fake clock is used, so tests do not sleep or need a
camera. One test uses OpenCV if installed and is skipped otherwise. A guard
test fails if any module in this folder imports serial, socket, HTTP or
async-network libraries.

### Files

`sources.py` frame sources · `monitor.py` status/age/FPS · `marker.py` detector ·
`preview.py` CLI and optional window · `config.py` env settings and URL
redaction · `tests/` unit tests
