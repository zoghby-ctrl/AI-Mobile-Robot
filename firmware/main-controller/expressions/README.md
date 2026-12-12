# Expression and gesture preview

[Open the reference sheet](../../../docs/software-release/expressions.svg) for all six 128 × 64 faces and a three-frame idle blink. Each tile comes from the same canvas that writes the PBM files. You can review the sheet in a browser without an OLED, a live clock or image conversion software.

![Idle, happy, thinking, confused, alert and sad faces with an open, closed and reopened idle blink](../../../docs/software-release/expressions.svg)

## Build and export

From the repository root with CMake 3.17+ and a C++17 compiler, build the host tools and run both tests.

```sh
cmake -S firmware/main-controller -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Open `build/test_out/contact-sheet.svg`. The preview test generates the sheet, the gesture timeline and 295 monochrome frames. For a separate export with Visual Studio on Windows, run the following command.

```powershell
.\build\bin\Release\expr_preview.exe --out build/preview
```

For a single-configuration generator such as Make or Ninja, use `./build/bin/expr_preview --out build/preview`. Without `--out`, the tool writes to `out/` under the current working directory.

## What to check

The top rows show **IDLE**, **HAPPY**, **THINKING**, **CONFUSED**, **ALERT** and **SAD** at time zero. The renderer advances in integer steps of 100 ms. Each face contributes 40 samples. The bottom row follows the first blink, which begins at 1,500 ms and lasts 120 ms.

| Time | PBM file under `frames/` | Eyes |
| --- | --- | --- |
| 1,400 ms | `IDLE_0014.pbm` | Open |
| 1,500 ms | `IDLE_0015.pbm` | Closed |
| 1,700 ms | `IDLE_0017.pbm` | Open again |

[ContactSheet](contact_sheet.hpp) checks the label order, nonempty distinct expression pixels, the closed eye centres and the restored idle frame. Missing files, write failures and invalid samples fail the process. A successful run prints `CONTACT SHEET PASSED` and `Total frames written: 295`. The [release runner](../../../pc/qa/final_round/README.md) checks the exported SVG labels, PBM files and timeline separately.

## Gestures

The last 55 frames show WAVE (25) and GREETING (30) with a happy face. Inspect `gesture_timeline.txt` for the symbolic servo targets. Both gestures should end at NEUTRAL. To check the CTest export, run `python pc/gesture_check/check_timeline.py build/test_out/gesture_timeline.txt`.

The [ESP32 controller](../../Board-sketches/RobotController/) uses its own conversation animations. These host previews do not drive servos or establish real travel limits.
