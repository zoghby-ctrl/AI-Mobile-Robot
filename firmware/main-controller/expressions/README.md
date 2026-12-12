# Expression and gesture preview

Open the exported contact sheet in a browser to review all six 128 × 64 faces and a three-frame idle blink. Each tile comes from the same canvas as the PBM files. You only need a laptop.

## Build and export

From the repository root with CMake 3.17+ and a C++17 compiler, build and test the preview.

```sh
cmake -S firmware/main-controller/expressions -B build
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

Open `build/test_out/contact-sheet.svg`. The preview test generates the sheet, the gesture timeline and 295 monochrome frames. For a separate export with Visual Studio on Windows, run the following command.

```powershell
.\build\Release\expr_preview.exe --out build/preview
```

For a single-configuration generator such as Make or Ninja, use `./build/expr_preview --out build/preview`. Without `--out`, the tool writes to `out/` under the current working directory.

## What to check

The top rows show **IDLE**, **HAPPY**, **THINKING**, **CONFUSED**, **ALERT** and **SAD** at time zero. The renderer advances in integer steps of 100 ms. Each face contributes 40 samples. The bottom row follows the first blink, which begins at 1,500 ms and lasts 120 ms.

| Time | PBM file under `frames/` | Eyes |
| --- | --- | --- |
| 1,400 ms | `IDLE_0014.pbm` | Open |
| 1,500 ms | `IDLE_0015.pbm` | Closed |
| 1,700 ms | `IDLE_0017.pbm` | Open again |

[ContactSheet](contact_sheet.hpp) checks the label order, nonempty distinct expression pixels, the closed eye centres and the restored idle frame. Missing files, write failures and invalid samples fail the process. A successful run prints `CONTACT SHEET PASSED` and `Total frames written: 295`.

## Gestures

The last 55 frames show WAVE (25) and GREETING (30) with a happy face. Inspect `gesture_timeline.txt` for the symbolic servo targets. Both gestures should end at NEUTRAL. To check the CTest export, run `python pc/gesture_check/check_timeline.py build/test_out/gesture_timeline.txt`.
