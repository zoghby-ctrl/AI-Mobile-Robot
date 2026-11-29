# expressions — host-side face & gesture preview

> **Scope:** `firmware/main-controller/expressions/`
> **Branch:** `feat/20-expression-preview`
> **Issue:** closes #20

---

## What is this?

A portable C++17 frame generator that lets you **preview all six robot expressions
and both arm gestures on a laptop** before the OLED driver is chosen or servo
travel is calibrated.  No hardware, no GPIO, no pin assignments, no guessed PWM
limits.

| File | Purpose |
|---|---|
| `canvas.hpp` | Monochrome 128 × 64 bitmap canvas; `writePBM()` exports frames |
| `expressions.hpp` | Face renderer (IDLE, HAPPY, THINKING, CONFUSED, ALERT, SAD) with injectable clock & blink timer |
| `gesture.hpp` | Symbolic gesture timeline (WAVE, GREETING, NONE) with fake ServoSink |
| `preview_main.cpp` | Demo entry point; exports PBM frames + gesture timeline text |
| `CMakeLists.txt` | Portable CMake build (MSVC / GCC / Clang, C++17, no third-party libs) |

---

## Quick start

### Prerequisites

- CMake ≥ 3.17
- Any C++17 compiler: **MSVC 2019+**, **GCC 9+**, or **Clang 10+**
- Optional: ImageMagick (`convert`) to assemble GIF animations

### Build (Windows — Visual Studio Developer PowerShell)

```powershell
cd firmware/main-controller/expressions

# Configure
cmake -B build -G "Visual Studio 17 2022" -A x64
# or for a single-config generator:
# cmake -B build -G "NMake Makefiles" -DCMAKE_BUILD_TYPE=Release

# Build
cmake --build build --config Release

# Run
.\build\Release\expr_preview.exe
```

### Build (Linux / macOS / WSL)

```bash
cd firmware/main-controller/expressions
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j4
./build/expr_preview
```

### Run the CTest smoke test

```bash
cd firmware/main-controller/expressions
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
cd build && ctest --verbose
```

---

## Output

```
out/
  frames/
    IDLE_0000.pbm  … IDLE_0039.pbm
    HAPPY_0040.pbm … HAPPY_0079.pbm
    THINKING_*.pbm
    CONFUSED_*.pbm
    ALERT_*.pbm
    SAD_*.pbm
    WAVE_*.pbm
    GREETING_*.pbm
  gesture_timeline.txt
```

### Viewing frames

**GIMP, feh, Eye of GNOME** — open any `.pbm` directly.

**ImageMagick (Linux/WSL):**
```bash
# View a single frame
display out/frames/HAPPY_0040.pbm

# Assemble an animated GIF for IDLE
convert -delay 10 out/frames/IDLE_*.pbm idle.gif && display idle.gif

# View the wave sequence
convert -delay 10 out/frames/WAVE_*.pbm wave.gif && display wave.gif
```

**Windows (PowerShell with ImageMagick installed):**
```powershell
magick convert -delay 10 out\frames\IDLE_*.pbm idle.gif
Start-Process idle.gif
```

**Quick terminal preview** — the binary prints ASCII-art for the first frame of
each expression directly to stdout (doubled columns for legibility):

```
##  = lit pixel
..  = dark pixel
```

### Reading the gesture timeline

`out/gesture_timeline.txt` lists every symbolic servo command with its
simulated timestamp:

```
0.000s  WAVE → MID
0.100s  WAVE → HIGH
0.300s  WAVE → MID
...
1.100s  WAVE → NEUTRAL
```

Servo positions are **symbolic** (`NEUTRAL`, `LOW`, `MID`, `HIGH`, `UP`).
Map them to real PWM pulse widths after physical calibration (see open
assumptions below).

---

## Configuring canvas size

The canvas defaults to 128 × 64.  To try a different panel layout, change
the template arguments in `preview_main.cpp`:

```cpp
// Example: 128 × 32 half-height panel
using MyCanvas = expr::MonoCanvas<128, 32>;
```

The face geometry constants (`EYE_R`, `BROW_OFFSET`, etc.) in `expressions.hpp`
will need re-tuning once the physical panel is in hand.

---

## Injecting a real clock (MCU path)

```cpp
// On ESP32 with Arduino framework:
expr::FaceRenderer face([]{ return millis() / 1000.0f; });
expr::GestureController gc([]{ return millis() / 1000.0f; }, realServoSink);
```

No other changes are needed; the renderer and controller are hardware-agnostic.

---

## Open hardware assumptions

Measure these **before** connecting real outputs.  Each TODO-HW item is also
noted in the relevant header comment.

| ID | What to measure | Where used |
|---|---|---|
| TODO-HW-1 | Panel width / height (128 × 64 vs 128 × 32) | `canvas.hpp` template args |
| TODO-HW-2 | I²C address (0x3C vs 0x3D) from OLED board markings | OLED driver init |
| TODO-HW-3 | Pixel-on polarity (1 = lit or 1 = dark) | `setPixel()` / driver contrast |
| TODO-HW-4 | Physical pixel pitch and eye-socket diameter on face plate | `EYE_R`, `MOUTH_R` |
| TODO-HW-5 | Eye radius in pixels | `EYE_R = 10` in `expressions.hpp` |
| TODO-HW-6 | Brow offset above eye centre | `BROW_OFFSET = 14` |
| TODO-HW-7 | OLED y-axis direction (top-to-bottom assumed) | all y-coordinates |
| TODO-HW-8 | x-shift if face is not centred on the OLED | eye / mouth x-offsets |
| TODO-HW-9 | Physical servo travel (degrees) for each named position | `ServoPos` mapping |
| TODO-HW-10 | PWM pulse widths (µs) for NEUTRAL / LOW / MID / HIGH / UP | `ServoSink` real impl |
| TODO-HW-11 | GPIO / LEDC channel for arm servo | MCU driver |
| TODO-HW-12 | Wave keyframe count vs arm collision clearance | `sequences::wave()` |

> **Note:** The `point` primitive is **reserved** in `canvas.hpp` for a future
> vector-stroke API.  Do not add it until MCU font metrics are known.

---

## Extending

### Adding a new expression

1. Add a value to `expr::Expression` in `expressions.hpp`.
2. Add a `case` to `drawBrows()`, `drawEyes()` / `drawOneEye()`, and `drawMouth()`.
3. Add `expressionName()` mapping.
4. Add the expression to `allExpressions[]` in `preview_main.cpp`.

### Adding a new gesture

1. Add a value to `expr::Gesture` in `gesture.hpp`.
2. Add a keyframe sequence function inside `namespace sequences`.
3. Add a `case` to `GestureController::setGesture()`.
4. Add a preview block in `preview_main.cpp`.

### Connecting a real servo

Replace the `ServoSink` lambda with a function that calls your PWM driver:

```cpp
auto realSink = [](expr::ServoPos p, float /*t*/) {
    uint16_t us = angleToMicros(p);   // fill in after TODO-HW-9/10
    ledcWrite(SERVO_CHANNEL, us);     // or servo.writeMicroseconds(us)
};
expr::GestureController gc(clockFn, realSink);
```

---

## Demo run log (recorded during development)

Environment: Windows 11, Visual Studio 2026 (MSVC 19.51), NMake generator.

```
Commands run:
  cmake -B build -G "NMake Makefiles" -DCMAKE_BUILD_TYPE=Release
  cmake --build build --config Release
  build\expr_preview.exe

Build output (clean, 0 warnings):
  [ 50%] Building CXX object CMakeFiles/expr_preview.dir/preview_main.cpp.obj
  [100%] Linking CXX executable expr_preview.exe
  [100%] Built target expr_preview

Runtime output (key lines):
  === AI-Mobile-Robot expression preview ===
  Output directory: …\expressions\out\frames

  [servo] 0.000s  servo → NEUTRAL          ← NONE gesture at startup

  | Expression: IDLE |    Wrote 40 frames
  | Expression: HAPPY |   Wrote 40 frames
  | Expression: THINKING | Wrote 40 frames
  | Expression: CONFUSED | Wrote 40 frames
  | Expression: ALERT |   Wrote 40 frames
  | Expression: SAD |     Wrote 40 frames

  | Gesture: WAVE |
    [servo] 0.000s  servo → MID
    [servo] 0.100s  servo → HIGH
    [servo] 0.300s  servo → MID
    [servo] 0.500s  servo → HIGH
    [servo] 0.700s  servo → MID
    [servo] 0.900s  servo → NEUTRAL
    Wave gesture complete.  Final servo position: NEUTRAL ✓

  | Gesture: GREETING |
    [servo] 0.000s  servo → LOW
    [servo] 0.150s  servo → MID
    [servo] 0.300s  servo → HIGH
    [servo] 0.450s  servo → UP
    [servo] 1.050s  servo → HIGH
    [servo] 1.200s  servo → MID
    [servo] 1.350s  servo → NEUTRAL
    Greeting gesture complete.  Final servo position: NEUTRAL ✓

  Total frames written: 303

CTest (ctest --verbose -C Release):
  1/1 Test #1: preview_runs ...  Passed   0.53 sec
  100% tests passed, 0 tests failed out of 1
```
