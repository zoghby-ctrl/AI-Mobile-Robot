# Offline preflight (`tools/preflight`)

One check to run before testing any final-round feature. It confirms that this
checkout can start the browser rehearsal (`python -m pc.demo --open`) and that
the local port is free, and it prints the exact start command.

Standard library only. It only reads files; the one thing it creates is a
short-lived socket on `127.0.0.1` to test the port.

## Run it

Works from the checkout or from any other folder: the script finds the
checkout from its own location.

Windows PowerShell:

```powershell
cd C:\path\to\AI-Mobile-Robot
python tools\preflight\preflight.py
python tools\preflight\preflight.py --port 8766      # try another port
python C:\path\to\AI-Mobile-Robot\tools\preflight\preflight.py   # from anywhere
echo $LASTEXITCODE
```

POSIX shell (Linux / macOS):

```sh
cd ~/AI-Mobile-Robot
python3 tools/preflight/preflight.py
python3 tools/preflight/preflight.py --port 8766
python3 ~/AI-Mobile-Robot/tools/preflight/preflight.py   # from anywhere
echo $?
```

## What it checks

| Check | Fails when | What it tells you |
|---|---|---|
| Checkout | the script is not inside a folder with `pc/` and `tools/preflight/` | keep it in the repo or pass `--root PATH` |
| Python | older than `requires-python` in `pyproject.toml` (3.10 if not set) | install a newer Python |
| Entry point | `pc/demo/__main__.py` (or `pc/demo.py`) missing or has a syntax error | `git pull` / check the file |
| Assets | an asset folder in `pc/demo` (`static`, `assets`, `web`, `www`, `templates`) is empty, or a path in `required_files.txt` is missing | `git checkout -- <path>` |
| Port | the port cannot be bound on `127.0.0.1` | the next free port and the matching commands |
| Folder | you are not in the checkout | the `cd` command to run first |

The default port is read from the demo's `--port` default in the source;
`--port N` checks another one.

The port is checked at one moment. Another program can take it between this
check and the start of the demo, so if the demo still reports the port in
use, run the check again or pick another port.

## Exit status

| Code | Meaning |
|---|---|
| 0 | ready, the start command is printed |
| 1 | checkout problem (Python, entry point, asset); fix the `FAIL` lines |
| 2 | bad command-line arguments |
| 3 | checkout fine, port busy; use the printed alternate port |

## Example output

```
  ok    checkout C:\Users\me\AI-Mobile-Robot
  ok    Python 3.12 (needs 3.10+)
  ok    entry point pc/demo/__main__.py
  ok    assets in pc/demo/static/
  BUSY  Port 8765 on 127.0.0.1 is in use by another program. Stop the program that uses it, or check another port: python "C:\Users\me\AI-Mobile-Robot\tools\preflight\preflight.py" --port 8766
  note  Alternate start command: python -m pc.demo --open --port 8766

NOT READY: the port is busy (exit 3).
```

## Tests

```
python -m unittest discover -s tools/preflight -v
```

The tests build a temporary fake checkout, copy the script into it, and run it
from another folder. They cover: ready, ready from the checkout, missing entry
point, missing file from `required_files.txt`, empty asset folder, syntax
error, busy port (a real listening socket), alternate port, bad `--port`, a
script outside any checkout, and that the check writes nothing.

## Adding required files

List extra files the rehearsal needs in `required_files.txt`, one path per
line relative to the repository root.
