# Demo startup check

In PowerShell, run `python tools/preflight/check.py`. In a POSIX shell, use `python3 tools/preflight/check.py`. From another folder, supply the full path to `check.py`. The script locates the checkout relative to its own file.

A successful check prints the launch command and exits with 0. It checks Python 3.11+, the offline demo files and a temporary loopback socket. It releases the socket immediately. If the default port is busy, repeat with `--port 8010` and use the same port when starting the demo.

Run `python -m unittest discover -s tools/preflight` to exercise a temporary checkout and busy port.
