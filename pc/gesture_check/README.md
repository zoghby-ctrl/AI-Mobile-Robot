# Check an exported gesture timeline

Run these commands from the repository root with Python 3.11 or newer.

```shell
python pc/gesture_check/check_timeline.py pc/gesture_check/fixtures/valid.txt
python -m unittest discover -s pc/gesture_check -v
```

The sample has four WAVE events spanning 1.000 s and three GREETING events spanning 0.800 s. Each gesture has its own clock. The checker reads the labeled events in file order and skips the startup row and duplicate servo log. The final labeled pose for each gesture must be NEUTRAL.

Pass the path to the host preview's `gesture_timeline.txt` to check a real export. To reproduce an error, run the same command with `pc/gesture_check/fixtures/invalid.txt`. The checker reports the WAVE line containing SIDEWAYS and exits with status 1.
