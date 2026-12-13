# Demo startup check

In PowerShell, run `python tools/preflight/check.py`. In a POSIX shell, use `python3 tools/preflight/check.py`. From another folder, supply the full path to `check.py`. The script locates the checkout relative to its own file.

A successful check prints the launch command and exits with 0. It checks Python 3.11+, the entry point syntax, the offline demo files and a temporary loopback socket. It releases the socket immediately. If the default port is busy, repeat with the suggested `--port` value and use the same port when starting the demo.

Run `python -m unittest discover -s tools/preflight` to exercise a temporary checkout and busy port.

## Examples from outside the checkout

PowerShell

```powershell
python "C:\Projects\AI-Mobile-Robot\tools\preflight\check.py" --port 8010
```

POSIX shell

```sh
python3 "$HOME/AI-Mobile-Robot/tools/preflight/check.py" --port 8010
```

Both `check.py` and its alias `preflight.py` exit with 1 for checkout or port problems and 2 for invalid arguments. If a port is busy, the check tries up to 20 other ports and prints a launch command for the first available one. Another process can take that port before startup.
