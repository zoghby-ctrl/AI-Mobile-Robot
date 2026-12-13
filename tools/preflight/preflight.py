"""Offline preflight for the AI-Mobile-Robot browser rehearsal.

Run it before testing any final-round feature:

    python tools/preflight/preflight.py            # from the checkout
    python path/to/checkout/tools/preflight/preflight.py   # from anywhere

It only reads files. The one thing it creates is a short-lived loopback
socket to see whether the demo port is free. Standard library only.

Exit status:
    0  ready
    1  the checkout is incomplete (Python too old, entry point or asset missing)
    2  bad command-line usage (argparse)
    3  the checkout is fine but the port is busy
"""

from __future__ import annotations

import argparse
import errno
import os
import re
import shlex
import socket
import sys
from dataclasses import dataclass, field
from pathlib import Path

EXIT_READY = 0
EXIT_CHECKOUT = 1
EXIT_PORT_BUSY = 3

ENTRY_MODULE = "pc.demo"
ENTRY_CANDIDATES = (Path("pc/demo/__main__.py"), Path("pc/demo.py"))
ASSET_DIR_NAMES = ("static", "assets", "web", "www", "templates")
MANIFEST_NAME = "required_files.txt"
DEFAULT_MIN_PYTHON = (3, 10)
FALLBACK_PORT = 8000
HOST = "127.0.0.1"


@dataclass
class Report:
    root: Path | None = None
    ok: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)   # each says what to do next
    port_problem: str | None = None
    start_command: str | None = None
    notes: list[str] = field(default_factory=list)
    cd: str | None = None

    @property
    def exit_code(self) -> int:
        if self.problems:
            return EXIT_CHECKOUT
        if self.port_problem:
            return EXIT_PORT_BUSY
        return EXIT_READY


# ---------- checkout ----------

def find_checkout(start: Path) -> Path | None:
    """Walk up from `start` to the folder that holds pc/ and tools/preflight/."""
    for folder in (start, *start.parents):
        if (folder / "pc").is_dir() and (folder / "tools" / "preflight").is_dir():
            return folder
    return None


def required_python(root: Path) -> tuple[int, int]:
    """Read requires-python from pyproject.toml if the project declares it."""
    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8", errors="replace")
        match = re.search(r'requires-python\s*=\s*["\']\s*>=\s*(\d+)\.(\d+)', text)
        if match:
            return int(match.group(1)), int(match.group(2))
    return DEFAULT_MIN_PYTHON


def find_entry(root: Path) -> Path | None:
    for candidate in ENTRY_CANDIDATES:
        if (root / candidate).is_file():
            return root / candidate
    return None


def manifest_files(root: Path) -> list[str]:
    """Extra required paths, one per line, relative to the checkout root."""
    manifest = root / "tools" / "preflight" / MANIFEST_NAME
    if not manifest.is_file():
        return []
    lines = manifest.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]


def demo_default_port(entry: Path) -> tuple[int, bool]:
    """Guess the demo's own default port and whether it accepts --port."""
    folder = entry.parent if entry.name == "__main__.py" else entry.with_suffix("")
    sources = [entry] + (sorted(folder.glob("*.py")) if folder.is_dir() else [])
    accepts_port, port = False, None
    for source in sources:
        text = source.read_text(encoding="utf-8", errors="replace")
        if "--port" in text:
            accepts_port = True
            match = re.search(r"--port[^\n]*?default\s*=\s*(\d{2,5})", text)
            if match and port is None:
                port = int(match.group(1))
        if port is None:
            match = re.search(r"\b(?:DEFAULT_)?PORT\s*=\s*(\d{2,5})\b", text)
            if match:
                port = int(match.group(1))
    return (port or FALLBACK_PORT), accepts_port


def check_checkout(root: Path, report: Report) -> Path | None:
    need = required_python(root)
    have = sys.version_info[:2]
    if have >= need:
        report.ok.append(f"Python {have[0]}.{have[1]} (needs {need[0]}.{need[1]}+)")
    else:
        report.problems.append(
            f"Python {have[0]}.{have[1]} is too old; the demo needs {need[0]}.{need[1]} or newer. "
            f"Install it, then run this check again with that python."
        )

    entry = find_entry(root)
    if entry is None:
        wanted = " or ".join(str(c) for c in ENTRY_CANDIDATES)
        report.problems.append(
            f"Demo entry point not found: expected {wanted} under {root}. "
            f"Run 'git status' and 'git pull' on main, or re-clone the repository."
        )
    else:
        try:
            compile(entry.read_text(encoding="utf-8"), str(entry), "exec")
        except SyntaxError as error:
            report.problems.append(
                f"{entry.relative_to(root)} has a syntax error on line {error.lineno}: {error.msg}. "
                f"Check for an unfinished merge or a half-saved file."
            )
        else:
            report.ok.append(f"entry point {entry.relative_to(root).as_posix()}")
        demo_dir = entry.parent if entry.name == "__main__.py" else None
        if demo_dir is not None:
            for name in ASSET_DIR_NAMES:
                folder = demo_dir / name
                if folder.is_dir():
                    if any(p.is_file() for p in folder.rglob("*")):
                        report.ok.append(f"assets in {folder.relative_to(root).as_posix()}/")
                    else:
                        report.problems.append(
                            f"Asset folder {folder.relative_to(root).as_posix()}/ is empty. "
                            f"Restore it with 'git checkout -- {folder.relative_to(root).as_posix()}'."
                        )

    for relative in manifest_files(root):
        path = root / relative
        if path.exists():
            report.ok.append(f"required file {relative}")
        else:
            report.problems.append(
                f"Missing required file {relative}. Restore it with 'git checkout -- {relative}' "
                f"or pull the latest main."
            )
    return entry


# ---------- port ----------

def port_is_free(port: int, host: str = HOST) -> tuple[bool, str]:
    """Try to bind a short-lived socket. The answer can change right after."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        if os.name != "nt":
            # Lets a port in TIME_WAIT count as free; a listening port still fails.
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((host, port))
        return True, ""
    except OSError as error:
        if error.errno in (errno.EADDRINUSE, getattr(errno, "WSAEADDRINUSE", -1), 10048):
            return False, "in use by another program"
        if error.errno in (errno.EACCES, 10013):
            return False, "not allowed (permission denied or reserved)"
        return False, str(error)
    finally:
        probe.close()


def next_free_port(start: int, tries: int = 20) -> int | None:
    for port in range(start + 1, min(start + 1 + tries, 65536)):
        if port_is_free(port)[0]:
            return port
    return None


def start_command(root: Path, port: int, default_port: int, accepts_port: bool) -> str:
    parts = ["python", "-m", ENTRY_MODULE, "--open"]
    if accepts_port and port != default_port:
        parts += ["--port", str(port)]
    return " ".join(parts)


def quote_path(path: Path) -> str:
    return f'"{path}"' if os.name == "nt" else shlex.quote(str(path))


def cd_command(root: Path) -> str:
    return f"cd {quote_path(root)}"


# ---------- main ----------

def run(argv: list[str] | None = None, script_dir: Path | None = None, cwd: Path | None = None) -> Report:
    parser = argparse.ArgumentParser(
        prog="preflight",
        description="Check the checkout and the local port before the offline browser rehearsal.",
    )
    parser.add_argument("--port", type=int, help="loopback port to check (default: the demo's default)")
    parser.add_argument("--root", type=Path, help="checkout folder (default: found from this script's location)")
    options = parser.parse_args(argv)
    if options.port is not None and not 1 <= options.port <= 65535:
        parser.error("--port must be between 1 and 65535")

    report = Report()
    script_dir = script_dir or Path(__file__).resolve().parent
    cwd = (cwd or Path.cwd()).resolve()
    root = options.root.resolve() if options.root else find_checkout(script_dir)
    if root is None or not (root / "pc").is_dir():
        report.problems.append(
            f"Could not find the AI-Mobile-Robot checkout from {script_dir}. "
            f"Keep this script at tools/preflight/ inside the repository, or pass --root PATH."
        )
        return report
    report.root = root
    report.ok.append(f"checkout {root}")

    entry = check_checkout(root, report)
    default_port, accepts_port = (FALLBACK_PORT, False) if entry is None else demo_default_port(entry)
    port = options.port if options.port is not None else default_port
    if options.port is not None and not accepts_port:
        report.notes.append("The demo source does not mention --port, so it may ignore the alternate port.")

    free, why = port_is_free(port)
    if free:
        report.ok.append(f"port {port} on {HOST} is free right now")
    else:
        alternate = next_free_port(port)
        script = root / "tools" / "preflight" / "preflight.py"
        hint = (
            f"Stop the program that uses it, or check another port: "
            f"python {quote_path(script)} --port {alternate}"
            if alternate else "Stop the program that uses it, then run this check again."
        )
        report.port_problem = f"Port {port} on {HOST} is {why}. {hint}"
        if alternate and accepts_port:
            report.notes.append(f"Alternate start command: {start_command(root, alternate, default_port, True)}")

    report.start_command = start_command(root, port, default_port, accepts_port)
    if cwd != root:
        report.cd = cd_command(root)
        report.notes.append(f"You are in {cwd}, not in the checkout. Go there first: {report.cd}")
    return report


def print_report(report: Report, out=sys.stdout) -> None:
    for line in report.ok:
        print(f"  ok    {line}", file=out)
    for line in report.problems:
        print(f"  FAIL  {line}", file=out)
    if report.port_problem:
        print(f"  BUSY  {report.port_problem}", file=out)
    for line in report.notes:
        print(f"  note  {line}", file=out)
    code = report.exit_code
    if code == EXIT_READY:
        print("\nREADY. Start the rehearsal with:", file=out)
        if report.cd:
            print(f"    {report.cd}", file=out)
        print(f"    {report.start_command}", file=out)
        print("(The port was free when checked; another program could still take it before startup.)", file=out)
    elif code == EXIT_PORT_BUSY:
        print("\nNOT READY: the port is busy (exit 3).", file=out)
    else:
        print("\nNOT READY: fix the FAIL lines above (exit 1).", file=out)


def main(argv: list[str] | None = None) -> int:
    report = run(argv)
    print_report(report)
    return report.exit_code


if __name__ == "__main__":
    sys.exit(main())
