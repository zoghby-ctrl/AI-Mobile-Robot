#!/usr/bin/env python3
"""Final offline regression runner (issue #58).

Run from the repository root with Python 3.11+ (standard library only):

    python pc/qa/final_round/run_final_regression.py

It reuses the repo's existing checks, replays the shared Egyptian Arabic demo
scenarios against both demo modes (built-in preview and loopback simulator), and
writes a Markdown + JSON report with the tested commit, exact commands,
environment, observed output and a PASS / FAIL / PENDING verdict per case.
Nothing here needs hardware, the internet or credentials (except `npm ci`).
"""
import argparse
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PY = sys.executable
PASS, FAIL, PENDING = "PASS", "FAIL", "PENDING"
TAIL_LINES = 14
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # ignore system proxies


# ---------------------------------------------------------------- helpers
def shown(args):
    return " ".join("python" if a == PY else str(a) for a in args)


def result(case_id, group, title, verdict, detail="", commands=(), output="", repro=()):
    return {"id": case_id, "group": group, "title": title, "verdict": verdict,
            "detail": detail, "commands": list(commands), "output": output, "repro": list(repro)}


def tail(text, lines=TAIL_LINES):
    rows = [r for r in text.strip().splitlines() if r.strip()]
    return "\n".join(rows[-lines:])


def run_command(args, *, cwd=ROOT, timeout=180):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        done = subprocess.run([str(a) for a in args], cwd=cwd, env=env, capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=timeout)
        return done.returncode, (done.stdout or "") + (done.stderr or "")
    except subprocess.TimeoutExpired as error:
        return 124, f"TIMEOUT after {timeout}s\n{error.stdout or ''}"
    except OSError as error:
        return 127, f"could not start: {error}"


def module_available(name):
    return importlib.util.find_spec(name) is not None


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def call(method, url, body=None, timeout=3.0):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with OPENER.open(request, timeout=timeout) as reply:
            return reply.status, json.loads(reply.read() or b"{}")
    except urllib.error.HTTPError as error:
        try:
            return error.code, json.loads(error.read() or b"{}")
        except ValueError:
            return error.code, {}


def same(a, b):
    """JSON equality where True is not 1."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b and isinstance(a, bool) == isinstance(b, bool)


def git_info(root=ROOT):
    def git(*args):
        try:
            done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=20)
            return done.stdout.strip() if done.returncode == 0 else None
        except (OSError, subprocess.TimeoutExpired):
            return None
    commit = git("rev-parse", "HEAD")
    if not commit:
        return {"commit": None, "branch": None, "dirty": None, "changes": ""}
    changes = git("status", "--porcelain") or ""
    return {"commit": commit, "branch": git("rev-parse", "--abbrev-ref", "HEAD"),
            "dirty": bool(changes), "changes": changes}


def tool_version(name, *flag):
    path = shutil.which(name)
    if not path:
        return "not found"
    code, out = run_command([path, *(flag or ("--version",))], timeout=20)
    return (out.strip().splitlines() or ["?"])[0]


def environment():
    return {"os": platform.platform(), "python": sys.version.split()[0], "executable": PY,
            "g++": tool_version("g++"), "clang++": tool_version("clang++"),
            "cmake": tool_version("cmake"), "node": tool_version("node"),
            "npm": tool_version("npm"), "pytest": "installed" if module_available("pytest") else "not installed"}


# ---------------------------------------------------------- command cases
def command_case(case_id, group, title, args, *, must=(), expect_code=0, needs_module=None,
                 timeout=180, cwd=ROOT, repro=()):
    commands = [shown(args)]
    if needs_module and not module_available(needs_module):
        return result(case_id, group, title, PENDING,
                      f"{needs_module} is not installed (python -m pip install {needs_module})", commands)
    code, out = run_command(args, cwd=cwd, timeout=timeout)
    missing = [m for m in must if m not in out]
    if code == expect_code and not missing:
        return result(case_id, group, title, PASS, f"exit {code}", commands, tail(out))
    why = f"exit {code}, expected {expect_code}" + (f"; output lacks {missing}" if missing else "")
    return result(case_id, group, title, FAIL, why, commands, tail(out), repro or commands)


def checkout_case(allow_dirty):
    info = git_info()
    if info["commit"] is None:
        return result("env-checkout", "setup", "Tested commit and clean checkout", PENDING,
                      "not a git checkout, so the tested commit cannot be recorded", ["git rev-parse HEAD"])
    if info["dirty"] and not allow_dirty:
        return result("env-checkout", "setup", "Tested commit and clean checkout", FAIL,
                      "working tree has uncommitted changes; commit or stash them, or pass --allow-dirty",
                      ["git status --porcelain"], tail(info["changes"]))
    return result("env-checkout", "setup", "Tested commit and clean checkout", PASS,
                  f"{info['commit']} on {info['branch']}", ["git rev-parse HEAD", "git status --porcelain"])


def python_cases():
    py = PY
    c = []
    c.append(command_case("py-demo-unit", "demo", "Demo unit tests", [py, "-m", "unittest", "discover", "-s", "pc/demo", "-p", "test_*.py"], must=["OK"]))
    c.append(command_case("py-scenarios", "demo", "Egyptian Arabic scenario fixtures (offline)", [py, "-m", "pc.demo_scenarios.validate"], must=["Verified 8 scenarios."]))
    c.append(command_case("py-blackbox-fixture", "simulator", "Black-box checks on the fixture server", [py, "pc/qa/blackbox_check.py", "--use-fixture"], must=["6/6 checks passed"]))
    c.append(command_case("py-sim-unit", "simulator", "Simulator unit tests", [py, "-m", "unittest", "discover", "-s", "pc/simulator"], must=["OK"]))
    c.append(command_case("py-sim-demo", "simulator", "Simulator HTTP rehearsal", [py, "pc/simulator/demo.py"], must=["ALL CHECKS PASSED"]))
    c.append(command_case("py-agent-unit", "agent", "Q&A unit tests", [py, "-m", "unittest", "discover", "-s", "pc/agent"], must=["OK"]))
    c.append(command_case("py-agent-smoke", "agent", "Q&A smoke check (fallback, delayed service)", [py, "pc/agent/demo_smoke.py"], must=["Delayed local service"]))
    c.append(command_case("py-intent", "agent", "Intent parser tests (ambiguous text, STOP)", [py, "-m", "pytest", "pc/intent", "-q"], needs_module="pytest", must=["passed"]))
    c.append(command_case("py-dashboard-unit", "dashboard", "Dashboard tests", [py, "-m", "unittest", "discover", "-s", "pc/dashboard/tests"], must=["OK"]))
    c.append(command_case("py-vision-unit", "vision", "Vision tests", [py, "-m", "unittest", "discover", "-s", "pc/vision", "-t", "."], must=["OK"]))
    c.append(command_case("py-vision-ok", "vision", "Vision preview: OK state", [py, "-m", "pc.vision", "--scenario", "ok", "--duration", "2"], must=["[OK]"]))
    c.append(command_case("py-vision-stale", "vision", "Vision preview: OK then STALE, marker hidden", [py, "-m", "pc.vision", "--scenario", "stale", "--freeze-after", "1", "--duration", "3.5"], must=["[OK]", "[STALE]", "marker=n/a"]))
    c.append(command_case("py-vision-missing", "vision", "Vision preview: ABSENT state", [py, "-m", "pc.vision", "--scenario", "missing", "--duration", "1"], must=["[ABSENT]"]))
    c.append(command_case("py-gesture-valid", "expressions", "Gesture timeline checker accepts the valid sample", [py, "pc/gesture_check/check_timeline.py", "pc/gesture_check/fixtures/valid.txt"], must=["WAVE: events=4"]))
    c.append(command_case("py-gesture-invalid", "expressions", "Gesture timeline checker rejects the invalid sample (negative control)", [py, "pc/gesture_check/check_timeline.py", "pc/gesture_check/fixtures/invalid.txt"], expect_code=1, must=["SIDEWAYS"]))
    c.append(command_case("py-gesture-unit", "expressions", "Gesture checker unit tests", [py, "-m", "unittest", "discover", "-s", "pc/gesture_check"], must=["OK"]))
    c.append(command_case("py-stt", "audio", "Speech-to-text fixture tests", [py, "-m", "pytest", "-q"], needs_module="pytest", cwd=ROOT / "pc/voice/stt", must=["passed"]))
    c.append(command_case("py-tts-unit", "audio", "Speech output tests (WAV format, hashes)", [py, "-B", "-m", "unittest", "discover", "-s", "pc/voice/tts", "-p", "test_*.py"], must=["OK"]))
    with tempfile.TemporaryDirectory() as tmp:
        for name, status in (("success", "played"), ("synthesis-failure", "synthesis_failed"), ("playback-failure", "playback_failed")):
            c.append(command_case(f"py-tts-{name}", "audio", f"Generated audio caption recovery: {name}",
                                  [py, "-B", "-m", "pc.voice.tts.demo_caption", "--case", name, "--output-dir", tmp], must=[f'"status": "{status}"']))
    c.append(command_case("py-runner-self", "runner", "Final-round runner self-test", [py, "-m", "unittest", "discover", "-s", "pc/qa/final_round"], must=["OK"]))
    return c


def protocol_cases():
    npm = shutil.which("npm")
    if not npm or not shutil.which("node"):
        return [result("node-protocol", "protocol", "Protocol contract (npm ci, npm test)", PENDING,
                       "Node.js 18+ and npm are not on PATH", ["npm ci", "npm test"])]
    cwd = ROOT / "protocols"
    code, out = run_command([npm, "ci"], cwd=cwd, timeout=300)
    if code != 0:
        return [result("node-protocol", "protocol", "Protocol contract", PENDING,
                       "npm ci failed (offline or registry blocked?); contract not exercised",
                       ["cd protocols", "npm ci"], tail(out))]
    # `npm run audit` is not run: it is the protocol PR's scope check and fails on any
    # branch that changes files outside protocols/.
    return [command_case("node-test", "protocol", "Protocol fixtures and schema (npm test)", [npm, "test"], cwd=cwd, must=["PASS"])]


def compiler():
    for name in ("g++", "clang++"):
        found = shutil.which(name)
        if found:
            return found
    return None


def firmware_cases():
    cxx = compiler()
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        exe_suffix = ".exe" if os.name == "nt" else ""
        # Drive controller host exercise
        if not cxx:
            out.append(result("cpp-control", "firmware", "C++ drive controller host exercise", PENDING,
                              "no g++ or clang++ on PATH", ["g++ -std=c++17 -Wall -Wextra firmware/main-controller/control/host_exercise.cpp firmware/main-controller/control/drive_controller.cpp -o host_exercise"]))
        else:
            exe = tmp / f"host_exercise{exe_suffix}"
            build = [cxx, "-std=c++17", "-Wall", "-Wextra", "firmware/main-controller/control/host_exercise.cpp", "firmware/main-controller/control/drive_controller.cpp", "-o", exe]
            code, text = run_command(build)
            if code != 0:
                out.append(result("cpp-control-build", "firmware", "C++ drive controller builds", FAIL, f"compiler exit {code}", [shown(build)], tail(text), [shown(build)]))
            else:
                out.append(command_case("cpp-control", "firmware", "C++ drive controller host exercise (STOP, expiry, heartbeat loss)", [exe], must=["ALL CHECKS PASSED"]))
        # Expression preview (#49 area)
        exp = ROOT / "firmware/main-controller/expressions"
        frames = tmp / "expr_out"
        cmake = shutil.which("cmake")
        exe = None
        if cmake:
            cfg = [cmake, "-S", exp, "-B", tmp / "build", "-DCMAKE_BUILD_TYPE=Release"]
            bld = [cmake, "--build", tmp / "build", "--config", "Release"]
            cmds = [shown(cfg), shown(bld)]
            code, text = run_command(cfg, timeout=240)
            if code == 0:
                code, text = run_command(bld, timeout=240)
            for cand in (tmp / "build/expr_preview", tmp / "build/expr_preview.exe", tmp / "build/Release/expr_preview.exe"):
                if cand.exists():
                    exe = cand
        elif cxx:
            exe = tmp / f"expr_preview{exe_suffix}"
            bld = [cxx, "-std=c++17", "-Wall", "-Wextra", "-Wpedantic", "-I", exp, exp / "preview_main.cpp", "-o", exe]
            cmds = [shown(bld)]
            code, text = run_command(bld, timeout=240)
        else:
            out.append(result("cpp-expr-build", "expressions", "Face and gesture host preview builds", PENDING, "no CMake, g++ or clang++ on PATH"))
            return out
        repro = ["printf '#include \"canvas.hpp\"\\nint main(){}\\n' > t.cpp",
                 "g++ -std=c++17 -fsyntax-only -I firmware/main-controller/expressions t.cpp"]
        if code != 0 or exe is None or not exe.exists():
            out.append(result("cpp-expr-build", "expressions", "Face and gesture host preview builds (C++17)", FAIL,
                              f"build exit {code}", cmds, tail(text), repro))
            return out
        out.append(result("cpp-expr-build", "expressions", "Face and gesture host preview builds (C++17)", PASS, "built", cmds, tail(text)))
        run = [exe, "--out", frames]
        code, text = run_command(run)
        out.append(result("cpp-expr-run", "expressions", "Preview exports frames", PASS if code == 0 and "Total frames written" in text else FAIL,
                          f"exit {code}", [shown(run)], tail(text)))
        out.extend(expression_content(frames))
    return out


def expression_content(frames):
    names = ["IDLE", "HAPPY", "THINKING", "CONFUSED", "ALERT", "SAD", "WAVE", "GREETING"]
    folder = frames / "frames"
    found = {n: sorted(folder.glob(f"{n}_*.pbm")) for n in names}
    empty = [n for n, files in found.items() if not files or any(f.stat().st_size == 0 for f in files)]
    idle_hashes = {hashlib.sha256(f.read_bytes()).hexdigest() for f in found["IDLE"]}
    counts = ", ".join(f"{n}={len(v)}" for n, v in found.items())
    res = [result("cpp-expr-six", "expressions", "All six expressions plus both gestures exported, nonempty", FAIL if empty else PASS,
                  f"missing or empty: {empty}" if empty else "all present", ["ls <out>/frames"], counts),
           result("cpp-expr-blink", "expressions", "Idle blink: IDLE frames are not all identical", PASS if len(idle_hashes) > 1 else FAIL,
                  f"{len(idle_hashes)} distinct IDLE frames", ["sha256 of <out>/frames/IDLE_*.pbm"])]
    timeline = frames / "gesture_timeline.txt"
    if timeline.exists():
        res.append(command_case("cpp-gesture-timeline", "expressions", "Exported gesture timeline passes the checker",
                                [PY, "pc/gesture_check/check_timeline.py", timeline], must=["WAVE:", "GREETING:"]))
    else:
        res.append(result("cpp-gesture-timeline", "expressions", "Exported gesture timeline passes the checker", FAIL, "gesture_timeline.txt was not written"))
    return res


# -------------------------------------------------- new final-round paths
NEW_PATHS = [
    ("new-45-preflight", "#45 startup preflight", "tools/preflight", "unittest", ["-m", "unittest", "discover", "-s", "tools/preflight"]),
    ("new-49-contact-sheet", "#49 expression contact sheet", None, "grep", None),
    ("new-53-vision-recovery", "#53 vision loss and recovery scenario", None, "grep", None),
    ("new-55-stop-parity", "#55 STOP/timeout parity", None, "grep", None),
    ("new-56-link-errors", "#56 simulator disconnect and malformed replies", "pc/demo/test_simulator_link.py", "unittest", ["-m", "unittest", "discover", "-s", "pc/demo", "-p", "test_simulator_link.py"]),
]
GREP_TARGETS = {
    "new-49-contact-sheet": ("firmware/main-controller/expressions", "contact"),
    "new-53-vision-recovery": ("pc/vision", "recover"),
    "new-55-stop-parity": ("firmware/main-controller/control", "parity"),
}


def tree_mentions(folder, word):
    for path in (ROOT / folder).rglob("*"):
        if path.is_file() and path.suffix in {".py", ".cpp", ".hpp", ".md", ".json", ".txt", ".txt"}:
            if word in path.name.lower() or word in path.read_text(encoding="utf-8", errors="ignore").lower():
                return str(path.relative_to(ROOT))
    return None


def new_path_cases():
    out = []
    for case_id, title, path, kind, args in NEW_PATHS:
        if kind == "unittest":
            if not (ROOT / path).exists():
                out.append(result(case_id, "new-paths", title, PENDING, f"{path} is not in this checkout, so the work has not landed"))
            else:
                out.append(command_case(case_id, "new-paths", title, [PY, *args], must=["OK"]))
        else:
            folder, word = GREP_TARGETS[case_id]
            hit = tree_mentions(folder, word)
            if hit is None:
                out.append(result(case_id, "new-paths", title, PENDING,
                                  f"nothing about '{word}' under {folder}, so the work has not landed"))
            else:
                out.append(result(case_id, "new-paths", title, PENDING,
                                  f"found {hit}; add a case here for the merged command, then re-run"))
    return out


# ---------------------------------------------------------- live services
class Service:
    def __init__(self, args, ready_url, label):
        self.args, self.ready_url, self.label = [str(a) for a in args], ready_url, label
        self.log = tempfile.TemporaryFile()
        self.proc = None

    def start(self, timeout=15):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
        self.proc = subprocess.Popen(self.args, cwd=ROOT, env=env, stdout=self.log, stderr=subprocess.STDOUT)
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"{self.label} exited early (code {self.proc.returncode}): {self.output()}")
            try:
                if call("GET", self.ready_url, timeout=1)[0] == 200:
                    return self
            except (OSError, ValueError):
                time.sleep(0.15)
        raise RuntimeError(f"{self.label} did not become ready in {timeout}s: {self.output()}")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()

    def output(self):
        self.log.seek(0)
        return tail(self.log.read().decode("utf-8", "replace"), 6)


class Trace:
    def __init__(self):
        self.lines = []

    def note(self, label, value):
        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
        self.lines.append(f"{label}: {text[:220]}")


def need(condition, message):
    if not condition:
        raise AssertionError(message)


def live_case(case_id, group, title, commands, fn):
    trace = Trace()
    try:
        fn(trace)
        verdict, detail = PASS, "observed output matched"
    except AssertionError as error:
        verdict, detail = FAIL, str(error)
    except Exception as error:  # setup or transport problem: nothing was verified
        verdict, detail = FAIL, f"{type(error).__name__}: {error}"
    return result(case_id, group, title, verdict, detail, commands, "\n".join(trace.lines[-TAIL_LINES:]),
                  commands if verdict == FAIL else ())


def demo_service(port, sim_port=None):
    args = [PY, "-m", "pc.demo", "--port", port]
    if sim_port:
        args += ["--simulator-port", sim_port]
    return Service(args, f"http://127.0.0.1:{port}/api/status", "demo")


def sim_service(port):
    return Service([PY, "pc/simulator/simulator.py", "--port", port], f"http://127.0.0.1:{port}/status", "simulator")


def ask(base, text, trace, **extra):
    code, reply = call("POST", f"{base}/api/ask", {"text": text, **extra})
    trace.note(f"POST /api/ask {text!r} {extra or ''}", f"{code} {reply}")
    return code, reply


def strip_volatile(reply):
    return {k: v for k, v in reply.items() if k not in {"trace", "latency_ms"}}


def replay_builtin(case):
    def run(trace):
        port = free_port()
        base = f"http://127.0.0.1:{port}"
        service = demo_service(port).start()
        try:
            for i, step in enumerate(case["steps"]):
                data, want = step["input"], step["expected"]
                if "text" in data:
                    extra = {"simulate_timeout": True} if data.get("simulate_timeout") else {}
                    code, reply = ask(base, data["text"], trace, **extra)
                    need(code == 200, f"step {i}: HTTP {code}")
                    need(same(want["response"], strip_volatile(reply)), f"step {i}: expected {want['response']}, got {strip_volatile(reply)}")
                elif data["trigger"] == "link-loss":
                    code, reply = call("POST", f"{base}/api/link-loss", {})
                    trace.note("POST /api/link-loss", f"{code} {reply}")
                    need(same(want["response"], reply), f"step {i}: expected {want['response']}, got {reply}")
                elif data["trigger"] == "watchdog-elapsed":
                    time.sleep(1.3)
                    trace.note("waited", "1.3 s with the heartbeat paused")
                elif data["trigger"] == "reconnect":
                    code, reply = call("POST", f"{base}/api/reconnect", {})
                    trace.note("POST /api/reconnect", f"{code} {reply}")
                    need(same(want["response"], reply), f"step {i}: expected {want['response']}, got {reply}")
                code, status = call("GET", f"{base}/api/status")
                trace.note("GET /api/status", status)
                for key, value in want["status"].items():
                    need(key in status and same(value, status[key]), f"step {i}: status.{key} expected {value!r}, got {status.get(key)!r}")
        finally:
            service.stop()
    return run


def builtin_extra_cases():
    def startup(trace):
        port = free_port()
        service = demo_service(port).start()
        try:
            code, status = call("GET", f"http://127.0.0.1:{port}/api/status")
            trace.note("GET /api/status", status)
            need(status.get("simulated") is True and status.get("moving") is False, "startup must be simulated and stopped")
            need(status.get("simulator_source") == "built-in" and status.get("chat_mode") == "offline", "expected built-in preview with offline chat")
            need(status.get("linear_mps") == 0 and status.get("angular_rps") == 0, "startup speeds must be zero")
        finally:
            service.stop()

    def stop_button(trace):
        port = free_port()
        base = f"http://127.0.0.1:{port}"
        service = demo_service(port).start()
        try:
            code, reply = call("POST", f"{base}/api/link-loss", {})
            trace.note("POST /api/link-loss", f"{code} {reply}")
            need(reply.get("accepted") is True, "link-loss rehearsal was not accepted")
            need(call("GET", f"{base}/api/status")[1]["moving"] is True, "wheels should be moving before STOP")
            start = time.time()
            code, reply = call("POST", f"{base}/api/stop", {})
            trace.note("POST /api/stop", f"{code} {reply}")
            status = call("GET", f"{base}/api/status")[1]
            trace.note("GET /api/status", status)
            need(reply.get("accepted") is True and status["moving"] is False, "STOP button did not stop motion")
            need(status.get("stop_reason") == "explicit-stop" and time.time() - start < 1.0, "STOP should be explicit and arrive before the 1 s watchdog")
        finally:
            service.stop()

    def ambiguous(trace):
        port = free_port()
        base = f"http://127.0.0.1:{port}"
        service = demo_service(port).start()
        try:
            for text in ("ما تتحركش شمال", "امشي", "لوّح وابتسم", "لا تقف"):
                code, reply = ask(base, text, trace)
                need(reply.get("kind") == "clarify", f"{text!r} should ask for clarification, got {reply.get('kind')}")
                status = call("GET", f"{base}/api/status")[1]
                need(status.get("last_action") is None and status.get("moving") is False, f"{text!r} must not send a command")
        finally:
            service.stop()
    return [
        live_case("builtin-startup", "built-in", "Built-in mode startup is simulated, stopped, offline chat", ["python -m pc.demo --port PORT", "GET /api/status"], startup),
        live_case("builtin-stop-button", "built-in", "Built-in mode: Stop button stops motion before the watchdog", ["POST /api/link-loss", "POST /api/stop", "GET /api/status"], stop_button),
        live_case("builtin-ambiguous", "built-in", "Built-in mode: ambiguous Arabic text asks for clarification, sends nothing", ["POST /api/ask {\"text\": \"امشي\"}"], ambiguous),
    ]


def builtin_scenario_cases():
    cases = json.loads((ROOT / "pc/demo_scenarios/scenarios.json").read_text(encoding="utf-8"))
    return [live_case(f"builtin-{c['id']}", "built-in", f"Built-in mode, fixture '{c['id']}' replayed over HTTP",
                      [f"python -m pc.demo --port PORT", f"replay pc/demo_scenarios/scenarios.json case {c['id']}"], replay_builtin(c)) for c in cases]


def move_on_simulator(sim_url, trace, seq=None):
    wait_for(lambda: call("GET", f"{sim_url}/status")[1].get("heartbeat_ok") is True, 3)
    status = call("GET", f"{sim_url}/status")[1]
    seq = (status["last_seq"] if status.get("last_seq") is not None else -1) + 1 if seq is None else seq
    body = {"version": 1, "seq": seq, "timestamp_ms": int(time.time() * 1000), "expires_ms": 2000, "action": "move", "linear_mps": 0.1}
    code, reply = call("POST", f"{sim_url}/command", body)
    trace.note("POST simulator /command move 0.1", f"{code} {reply}")
    need(reply.get("accepted") is True, f"setup move not accepted: {reply}")
    return seq


def wait_for(predicate, seconds, step=0.1):
    start = time.time()
    while time.time() - start < seconds:
        value = predicate()
        if value:
            return time.time() - start
        time.sleep(step)
    return None


def loopback_cases():
    sim_port, demo_port = free_port(), free_port()
    sim_url, base = f"http://127.0.0.1:{sim_port}", f"http://127.0.0.1:{demo_port}"
    cmds = [f"python pc/simulator/simulator.py --port {sim_port}", f"python -m pc.demo --port {demo_port} --simulator-port {sim_port}"]
    results = []
    sim = sim_service(sim_port)
    demo = demo_service(demo_port, sim_port)
    try:
        sim.start()
        results.append(command_case("loop-blackbox", "loopback", "Black-box checks against the real simulator (fresh)",
                                    [PY, "pc/qa/blackbox_check.py", "--base-url", sim_url, "--fresh"], must=["6/6 checks passed"]))
        demo.start()
    except Exception as error:
        sim.stop(); demo.stop()
        return results + [result("loop-setup", "loopback", "Loopback services start", FAIL, str(error), cmds, "", cmds)]

    def sim_status():
        return call("GET", f"{sim_url}/status")[1]

    def connect(trace):
        status = call("GET", f"{base}/api/status")[1]
        trace.note("GET /api/status", status)
        need(status.get("simulator_source") == "external" and status.get("simulator_available") is True, "demo should report the external simulator as available")
        need(status.get("simulated") is True and status.get("moving") is False, "simulated and stopped expected")

    def wave(trace):
        code, reply = ask(base, "لوّح بإيدك", trace)
        need(reply.get("kind") == "command" and reply.get("accepted") is True, f"wave not accepted: {reply}")
        status = sim_status(); trace.note("simulator /status", status)
        need(status["last_action"] == "gesture" and status["moving"] is False, "wave must update last_action and leave wheels stopped")

    def ambiguous(trace):
        before = sim_status()
        for text in ("ما تتحركش شمال", "امشي"):
            need(ask(base, text, trace)[1].get("kind") == "clarify", f"{text!r} should clarify")
        after = sim_status(); trace.note("simulator /status", after)
        need(before["last_seq"] == after["last_seq"] and before["last_action"] == after["last_action"] and not after["moving"], "ambiguous text sent a command")

    def fallback(trace):
        before = sim_status()
        question = "المحاكي بيوضح إيه؟"
        first = ask(base, question, trace, simulate_timeout=True)[1]
        second = ask(base, question, trace)[1]
        need(first.get("backend") == "fallback", f"first answer should be a fallback, got {first.get('backend')}")
        need(second.get("backend") == "fake" and first.get("text") == second.get("text"), "recovery should return the offline example with the same caption")
        after = sim_status()
        need(before["last_seq"] == after["last_seq"] and before["last_action"] == after["last_action"], "chat must not send commands")

    def typed_stop(trace):
        seq = move_on_simulator(sim_url, trace)
        need(sim_status()["moving"] is True, "simulator should be moving before STOP")
        start = time.time()
        reply = ask(base, "لا، قف", trace)[1]
        status = sim_status(); trace.note("simulator /status", status)
        need(reply.get("action") == "stop" and reply.get("accepted") is True, f"typed STOP not accepted: {reply}")
        need(status["moving"] is False and status["linear_mps"] == 0, "wheels must be zero after STOP")
        need(status["last_seq"] == seq, "STOP must not advance last_seq")
        need(time.time() - start < 1.0, "STOP took longer than the 1 s watchdog window")

    def stop_button(trace):
        move_on_simulator(sim_url, trace)
        code, reply = call("POST", f"{base}/api/stop", {})
        trace.note("POST /api/stop", f"{code} {reply}")
        status = sim_status(); trace.note("simulator /status", status)
        need(reply.get("accepted") is True and status["moving"] is False, "Stop button did not stop the simulator")

    def outage(trace):
        sim.stop()
        gone = wait_for(lambda: call("GET", f"{base}/api/status")[1].get("simulator_available") is False, 4)
        status = call("GET", f"{base}/api/status")[1]; trace.note("GET /api/status after simulator stopped", status)
        need(gone is not None, "demo did not report the simulator as unavailable")
        need("moving" not in status, "demo should hide simulator telemetry while it is unavailable")
        reply = ask(base, "المحاكي بيوضح إيه؟", trace)[1]
        need(reply.get("kind") == "chat" and reply.get("text"), "demo stopped answering questions during the outage")
        sim.start()
        back = wait_for(lambda: call("GET", f"{base}/api/status")[1].get("simulator_available") is True, 6)
        need(back is not None, "demo did not reconnect after the simulator restarted")
        status = call("GET", f"{base}/api/status")[1]; trace.note("GET /api/status after restart", status)
        need(status["moving"] is False, "wheels must stay stopped after reconnect")
        reply = ask(base, "حرك إيدك", trace)[1]
        need(reply.get("accepted") is True, f"new wave rejected after recovery: {reply}")
        need(sim_status()["moving"] is False, "wheels moved after recovery")

    def link_loss(trace):
        need(wait_for(lambda: sim_status()["heartbeat_ok"] is True, 3) is not None, "demo heartbeat is not reaching the simulator")
        move_on_simulator(sim_url, trace)
        need(sim_status()["moving"] is True, "simulator should be moving before link loss")
        demo.stop(); t0 = time.time()
        stopped = wait_for(lambda: sim_status()["moving"] is False, 3)
        status = sim_status(); trace.note(f"simulator /status after {stopped if stopped is None else round(stopped, 2)} s without heartbeats", status)
        need(stopped is not None and stopped <= 1.6, f"watchdog did not stop motion within 1.6 s (took {stopped})")
        need(status["heartbeat_ok"] is False and status["linear_mps"] == 0, "heartbeat_ok must be false and speeds zero")
        demo.start()
        ok = wait_for(lambda: sim_status()["heartbeat_ok"] is True, 3)
        status = sim_status(); trace.note("simulator /status after the demo restarted", status)
        need(ok is not None, "heartbeat did not recover")
        need(status["moving"] is False and status["linear_mps"] == 0, "recovery must not resume old motion")

    try:
        results += [
            live_case("loop-connect", "loopback", "Loopback mode: demo connects to the simulator", cmds, connect),
            live_case("loop-wave", "loopback", "Loopback mode: wave accepted, wheels stopped", cmds, wave),
            live_case("loop-ambiguous", "loopback", "Loopback mode: ambiguous text sends no command", cmds, ambiguous),
            live_case("loop-fallback", "loopback", "Loopback mode: chat fallback, then recovery", cmds, fallback),
            live_case("loop-stop-typed", "loopback", "Loopback mode: typed STOP", cmds, typed_stop),
            live_case("loop-stop-button", "loopback", "Loopback mode: Stop button", cmds, stop_button),
            live_case("loop-outage", "loopback", "Loopback mode: simulator outage and recovery", cmds, outage),
            live_case("loop-link-loss", "loopback", "Loopback mode: heartbeat loss stops motion, recovery does not resume it", cmds, link_loss),
        ]
    finally:
        sim.stop(); demo.stop()
    return results


def dashboard_cases():
    fixture = json.loads((ROOT / "pc/dashboard/fixtures/sample_status.json").read_text(encoding="utf-8"))
    labels = [f["label"] for f in fixture["frames"]]
    seen = {}

    def sample(trace):
        port = free_port()
        service = Service([PY, "pc/dashboard/dashboard_server.py", "--mode", "sample", "--port", port], f"http://127.0.0.1:{port}/api/mode", "dashboard").start()
        try:
            deadline = time.time() + 3 * len(labels) + 6
            while time.time() < deadline and set(seen) != set(labels):
                env = call("GET", f"http://127.0.0.1:{port}/api/status")[1]
                if env.get("frame_label") not in seen:
                    seen[env.get("frame_label")] = env
                    trace.note(f"frame {env.get('frame_label')!r}", f"state={env.get('state')} reason={env.get('reason')}")
                time.sleep(0.5)
        finally:
            service.stop()
        need(set(seen) == set(labels), f"frames never seen: {sorted(set(labels) - set(seen))}")
        states = {e["state"] for e in seen.values()}
        need(len(states) >= 3, f"expected ok, disconnected and invalid states, saw {states}")

    def bounds(trace):
        for frame in fixture["frames"]:
            status = frame.get("status")
            if not status:
                continue
            trace.note(frame["label"], f"linear_mps={status['linear_mps']} angular_rps={status['angular_rps']}")
            need(abs(status["linear_mps"]) <= 0.25 and abs(status["angular_rps"]) <= 0.8,
                 f"frame '{frame['label']}' shows linear_mps={status['linear_mps']}, beyond the v1 limit of 0.25 m/s")

    def live(trace):
        sim_port, dash_port = free_port(), free_port()
        sim = sim_service(sim_port).start()
        dash = Service([PY, "pc/dashboard/dashboard_server.py", "--mode", "live", "--port", dash_port, "--simulator-url", f"http://127.0.0.1:{sim_port}"],
                       f"http://127.0.0.1:{dash_port}/api/mode", "dashboard").start()
        url = f"http://127.0.0.1:{dash_port}/api/status"
        try:
            env = call("GET", url)[1]; trace.note("simulator up", f"state={env['state']}")
            need(env["state"] == "ok" and env["status"]["simulated"] is True, "dashboard should be connected to the simulator")
            sim.stop()
            gone = wait_for(lambda: call("GET", url)[1]["state"] == "disconnected", 4)
            env = call("GET", url)[1]; trace.note("simulator stopped", f"state={env['state']} status={env['status']}")
            need(gone is not None and env["status"] is None, "dashboard should show disconnected and keep no stale values")
            sim.start()
            back = wait_for(lambda: call("GET", url)[1]["state"] == "ok", 5)
            env = call("GET", url)[1]; trace.note("simulator restarted", f"state={env['state']}")
            need(back is not None, "dashboard did not recover")
        finally:
            dash.stop(); sim.stop()
    return [
        live_case("dash-sample-states", "dashboard", "Dashboard sample mode cycles through every sample state", ["python pc/dashboard/dashboard_server.py --mode sample --port PORT", "poll GET /api/status"], sample),
        live_case("dash-sample-limits", "dashboard", "Dashboard sample speeds stay within the v1 protocol limits", ["read pc/dashboard/fixtures/sample_status.json"], bounds),
        live_case("dash-live", "dashboard", "Dashboard live mode: connected, disconnected, recovered", ["python pc/simulator/simulator.py --port S", "python pc/dashboard/dashboard_server.py --mode live --simulator-url http://127.0.0.1:S"], live),
    ]


# ------------------------------------------------------------------ report
def summarize(results):
    return {v: sum(r["verdict"] == v for r in results) for v in (PASS, FAIL, PENDING)}


def overall(results, strict=False):
    counts = summarize(results)
    if counts[FAIL]:
        return FAIL
    if counts[PENDING]:
        return FAIL if strict else PENDING
    return PASS


def render_report(meta, results):
    counts = summarize(results)
    lines = [f"# Final offline regression report (issue #58)", "",
             f"**Overall verdict: {overall(results)}** ({counts[PASS]} pass, {counts[FAIL]} fail, {counts[PENDING]} pending)", "",
             "## Tested build", "",
             f"- Commit: `{meta['git']['commit'] or 'UNKNOWN (not a git checkout)'}`",
             f"- Branch: `{meta['git']['branch']}`",
             f"- Working tree: {'dirty' if meta['git']['dirty'] else 'clean' if meta['git']['dirty'] is not None else 'unknown'}",
             f"- Run at (UTC): {meta['started']}",
             f"- Command: `{meta['invocation']}`", "", "## Environment", ""]
    lines += [f"- {k}: {v}" for k, v in meta["env"].items()]
    lines += ["", "## Results", "", "| Verdict | Case | Detail |", "| --- | --- | --- |"]
    lines += [f"| {r['verdict']} | `{r['id']}` {r['title']} | {r['detail'].splitlines()[0] if r['detail'] else ''} |" for r in results]
    bad = [r for r in results if r["verdict"] == FAIL]
    lines += ["", "## Failing paths (smallest reproduction)", ""]
    if not bad:
        lines.append("None.")
    for r in bad:
        lines += [f"### `{r['id']}` {r['title']}", "", r["detail"], "", "```text"] + (r["repro"] or r["commands"]) + ["```", ""]
    pend = [r for r in results if r["verdict"] == PENDING]
    lines += ["## Pending (not verified)", ""] + ([f"- `{r['id']}` {r['title']}: {r['detail']}" for r in pend] or ["None."])
    lines += ["", "## Observed output per case", ""]
    for r in results:
        lines += [f"### {r['verdict']} `{r['id']}` {r['title']}", "", "Commands:", "", "```text"] + (r["commands"] or ["(none)"]) + ["```", ""]
        if r["output"]:
            lines += ["Observed:", "", "```text", r["output"], "```", ""]
    lines += ["## Not covered by this laptop-only run", "",
              "- Real robot hardware: motor direction, real STOP timing, servo travel, OLED, camera, microphone and speaker.",
              "- Audible playback and real Egyptian Arabic pronunciation (the audio tone is a synthetic test signal).",
              "- Browser appearance of the demo and dashboard pages (the runner checks their HTTP APIs).",
              "- Ollama model replies (the offline chat adapter and forced timeouts are covered)."]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=HERE / "reports", help="report folder (ignored by Git)")
    parser.add_argument("--allow-dirty", action="store_true", help="do not fail on uncommitted changes")
    parser.add_argument("--strict", action="store_true", help="count PENDING as failure for the exit code")
    parser.add_argument("--skip-live", action="store_true", help="skip the server-based cases")
    args = parser.parse_args(argv)

    started = datetime.now(timezone.utc)
    meta = {"git": git_info(), "env": environment(), "started": started.strftime("%Y-%m-%d %H:%M:%S"),
            "invocation": "python pc/qa/final_round/run_final_regression.py" + (" " + " ".join(argv) if argv else "")}
    results = [checkout_case(args.allow_dirty)]
    stages = [python_cases, protocol_cases, firmware_cases, new_path_cases]
    if not args.skip_live:
        stages += [builtin_scenario_cases, builtin_extra_cases, loopback_cases, dashboard_cases]
    for stage in stages:
        try:
            produced = stage()
        except Exception as error:  # a missing file or tool must become a FAIL, not a crash
            produced = [result(f"stage-{stage.__name__}", "runner", f"{stage.__name__} could not run", FAIL,
                               f"{type(error).__name__}: {error}")]
        for r in produced:
            results.append(r)
            print(f"{r['verdict']:8} {r['id']:26} {r['detail'].splitlines()[0] if r['detail'] else ''}", flush=True)

    folder = args.out / started.strftime("final-regression-%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "report.md").write_text(render_report(meta, results), encoding="utf-8")
    (folder / "report.json").write_text(json.dumps({"meta": meta, "results": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    counts = summarize(results)
    print(f"\nOverall: {overall(results, args.strict)}  pass={counts[PASS]} fail={counts[FAIL]} pending={counts[PENDING]}")
    print(f"Report: {folder / 'report.md'}")
    return 1 if overall(results, args.strict) == FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
