#!/usr/bin/env python3
"""Black-box acceptance checks for the hardware-free loopback demo (issue #31).

Talks to the simulator only over HTTP (POST /heartbeat, POST /command,
GET /status) as described in protocols/README.md. It imports nothing from the
simulator. Standard library only.

    python3 pc/qa/blackbox_check.py --base-url http://127.0.0.1:8765
    python3 pc/qa/blackbox_check.py --use-fixture      # against fixtures/fake_sim.py

Exit codes: 0 all checks passed, 1 at least one check failed, 2 setup problem
(bad URL, simulator unreachable).
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

DEFAULT_URL = os.environ.get("QA_SIM_URL", "http://127.0.0.1:8765")
HERE = os.path.dirname(os.path.abspath(__file__))

HTTP_TIMEOUT_S = 2.0          # per request
POLL_INTERVAL_S = 0.05
HEARTBEAT_TIMEOUT_S = 1.0     # protocol: heartbeat age 1000 ms zeroes motion
WATCHDOG_SLACK_S = 0.6        # allowed lateness before we call it a failure
EARLY_STOP_SLACK_S = 0.2      # motion must not stop earlier than timeout - this
MOTION_TTL_MS = 2000          # longer than the watchdog so TTL cannot explain a stop
STATUS_KEYS = {"simulated", "heartbeat_ok", "moving", "linear_mps", "angular_rps",
               "last_action", "last_seq", "emotion"}
STATE_KEYS = ("moving", "linear_mps", "angular_rps", "last_action", "last_seq", "emotion")
OK_ACK = {"accepted": True, "reason": None}


class CheckFailure(Exception):
    pass


class SetupError(Exception):
    pass


class Client:
    """Minimal HTTP client that records every exchange for diagnostics."""

    def __init__(self, base_url):
        self.base_url = base_url.rstrip("/")
        self.trace = []

    def _call(self, method, path, data=None):
        headers = {"Content-Type": "application/json"} if data is not None else {}
        request = urllib.request.Request(self.base_url + path, data=data,
                                         method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_S) as response:
                code, raw = response.status, response.read()
        except urllib.error.HTTPError as error:
            code, raw = error.code, error.read()
        except (urllib.error.URLError, OSError) as error:
            raise SetupError(f"{method} {self.base_url}{path} failed: {error}") from error
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except ValueError:
            parsed = None
        self.trace.append({"request": f"{method} {path}",
                           "sent": None if data is None else data.decode("utf-8", "replace"),
                           "http": code, "received": parsed if parsed is not None else raw[:200]})
        return code, parsed

    def status(self):
        code, body = self._call("GET", "/status")
        expect(code == 200, "GET /status must return HTTP 200", 200, code)
        expect(isinstance(body, dict) and set(body) == STATUS_KEYS,
               "GET /status must return exactly the documented keys", sorted(STATUS_KEYS), body)
        return body

    def post_json(self, path, obj):
        return self._call("POST", path, json.dumps(obj).encode("utf-8"))

    def post_raw(self, path, text):
        return self._call("POST", path, text.encode("utf-8"))


def expect(condition, message, expected, observed):
    if not condition:
        raise CheckFailure(f"{message}\n    expected: {expected!r}\n    observed: {observed!r}")


def snapshot(status):
    return {key: status[key] for key in STATE_KEYS}


class Context:
    def __init__(self, client, fresh):
        self.client = client
        self.fresh = fresh
        self.seq = None

    def status(self):
        return self.client.status()

    def next_seq(self):
        if self.seq is None:
            last = self.client.status()["last_seq"]
            self.seq = 0 if last is None else last + 1
        value = self.seq
        self.seq += 1          # gaps are allowed by the protocol
        return value

    def envelope(self, action, expires_ms=1000, timestamp_ms=None, **fields):
        now_ms = int(time.time() * 1000)
        return {"version": 1, "seq": self.next_seq(),
                "timestamp_ms": now_ms if timestamp_ms is None else timestamp_ms,
                "expires_ms": expires_ms, "action": action, **fields}

    def command(self, action, **kwargs):
        return self.client.post_json("/command", self.envelope(action, **kwargs))

    def heartbeat(self):
        code, body = self.client.post_json("/heartbeat", {})
        expect((code, body) == (200, OK_ACK), "POST /heartbeat with {} must be accepted",
               (200, OK_ACK), (code, body))

    def quiesce(self):
        """Known baseline for each check: stop (always accepted) and fresh heartbeat."""
        code, body = self.command("stop")
        expect((code, body) == (200, OK_ACK), "baseline stop must be accepted", (200, OK_ACK), (code, body))
        self.heartbeat()
        state = self.status()
        expect(not state["moving"] and state["linear_mps"] == 0 and state["angular_rps"] == 0,
               "baseline stop must leave zero motion", "moving=False, speeds 0", snapshot(state))


def expect_rejected(ctx, label, send, http, reason):
    before = snapshot(ctx.status())
    code, body = send()
    expect((code, body) == (http, {"accepted": False, "reason": reason}),
           f"{label}: wrong rejection", (http, {"accepted": False, "reason": reason}), (code, body))
    after = snapshot(ctx.status())
    expect(before == after, f"{label}: a rejected request must not change state", before, after)


# ---------------------------------------------------------------- checks

def check_startup_zero_motion(ctx):
    state = ctx.status()
    expect(state["simulated"] is True, "status must report simulated=true", True, state["simulated"])
    expect(state["moving"] is False, "motion must be off", False, state["moving"])
    expect(state["linear_mps"] == 0 and state["angular_rps"] == 0,
           "both speeds must be zero", "0 and 0", (state["linear_mps"], state["angular_rps"]))
    if ctx.fresh:
        startup = {"simulated": True, "heartbeat_ok": False, "moving": False, "linear_mps": 0,
                   "angular_rps": 0, "last_action": None, "last_seq": None, "emotion": "idle"}
        expect(state == startup, "--fresh: a new session must report the exact startup state",
               startup, state)


def check_wave_updates_status(ctx):
    ctx.quiesce()
    code, body = ctx.command("gesture", gesture="wave")
    sent_seq = ctx.client.trace[-1]["sent"]
    expect((code, body) == (200, OK_ACK), "wave must be accepted", (200, OK_ACK), (code, body))
    seq = json.loads(sent_seq)["seq"]
    state = ctx.status()
    expect(state["last_action"] == "gesture", "last_action must become 'gesture'", "gesture", state["last_action"])
    expect(state["last_seq"] == seq, "last_seq must equal the wave seq", seq, state["last_seq"])
    expect(state["moving"] is False, "wave must not start motion", False, state["moving"])


def check_malformed_rejected(ctx):
    ctx.quiesce()
    expect_rejected(ctx, "malformed JSON", lambda: ctx.client.post_raw("/command", "{"),
                    400, "invalid_json")
    expect_rejected(ctx, "unknown action", lambda: ctx.command("dance"), 400, "invalid_command")
    expect_rejected(ctx, "move without linear_mps", lambda: ctx.command("move"),
                    400, "invalid_command")
    expect_rejected(ctx, "linear_mps above 0.25", lambda: ctx.command("move", linear_mps=0.251),
                    400, "invalid_command")


def check_expired_motion_rejected(ctx):
    ctx.quiesce()
    stale = int(time.time() * 1000) - 60_000     # far past, immune to small clock skew
    expect_rejected(ctx, "expired move",
                    lambda: ctx.command("move", linear_mps=0.1, expires_ms=1000, timestamp_ms=stale),
                    409, "expired_command")


def check_stop_zeros_motion(ctx):
    ctx.quiesce()
    code, body = ctx.command("move", linear_mps=0.1, expires_ms=MOTION_TTL_MS)
    expect((code, body) == (200, OK_ACK), "move must be accepted with a fresh heartbeat", (200, OK_ACK), (code, body))
    state = ctx.status()
    expect(state["moving"] is True and state["linear_mps"] == 0.1,
           "move must set moving=true and linear_mps=0.1", "moving=True, linear_mps=0.1", snapshot(state))
    seq_before = state["last_seq"]
    code, body = ctx.command("stop")
    expect((code, body) == (200, OK_ACK), "stop must be accepted", (200, OK_ACK), (code, body))
    state = ctx.status()
    expect(state["moving"] is False and state["linear_mps"] == 0 and state["angular_rps"] == 0,
           "stop must zero both speeds", "moving=False, speeds 0", snapshot(state))
    expect(state["last_action"] == "stop", "last_action must become 'stop'", "stop", state["last_action"])
    expect(state["last_seq"] == seq_before, "stop must not advance last_seq", seq_before, state["last_seq"])


def check_heartbeat_loss_zeros_motion(ctx):
    ctx.quiesce()
    started = time.monotonic()
    ctx.heartbeat()                                   # last heartbeat we will send
    code, body = ctx.command("move", linear_mps=0.1, expires_ms=MOTION_TTL_MS)
    expect((code, body) == (200, OK_ACK), "move must be accepted", (200, OK_ACK), (code, body))
    state = ctx.status()
    expect(state["moving"] is True, "motion must be active before heartbeat loss", True, snapshot(state))
    wait_limit = HEARTBEAT_TIMEOUT_S + WATCHDOG_SLACK_S
    deadline = started + wait_limit
    while state["moving"]:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(POLL_INTERVAL_S, remaining))
        state = ctx.status()
    elapsed = time.monotonic() - started
    expect(state["moving"] is False and elapsed <= wait_limit,
           "motion must be observed stopped within the watchdog window",
           f"moving=False within {wait_limit:.1f}s of the last heartbeat",
           {**snapshot(state), "elapsed_s": round(elapsed, 3)})
    expect(elapsed >= HEARTBEAT_TIMEOUT_S - EARLY_STOP_SLACK_S,
           "motion stopped before the heartbeat timeout (TTL was 2000 ms)",
           f">= {HEARTBEAT_TIMEOUT_S - EARLY_STOP_SLACK_S:.1f}s", f"{elapsed:.2f}s")
    expect(state["heartbeat_ok"] is False, "heartbeat_ok must be false after loss", False, state["heartbeat_ok"])
    expect(state["linear_mps"] == 0 and state["angular_rps"] == 0,
           "both speeds must be zero after loss", "0 and 0", snapshot(state))
    ctx.heartbeat()                                   # recovery alone must not resume motion
    time.sleep(0.3)
    state = ctx.status()
    expect(state["moving"] is False and state["linear_mps"] == 0 and state["angular_rps"] == 0,
           "a heartbeat alone must keep both speeds at zero", "moving=False, speeds 0", snapshot(state))


CHECKS = [
    ("startup gives zero motion", check_startup_zero_motion),
    ("wave updates status", check_wave_updates_status),
    ("malformed commands are rejected", check_malformed_rejected),
    ("expired motion is rejected", check_expired_motion_rejected),
    ("stop zeros motion", check_stop_zeros_motion),
    ("heartbeat loss zeros motion", check_heartbeat_loss_zeros_motion),
]


# ---------------------------------------------------------------- runner

def validate_base_url(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or not parsed.hostname:
        raise SetupError(f"--base-url must look like http://127.0.0.1:8765 (got {url!r})")
    if parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise SetupError(f"Refusing non-loopback host {parsed.hostname!r}: these checks send motion "
                         "commands and are for the simulator only, never real hardware.")
    return url


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start_fixture():
    port = free_port()
    process = subprocess.Popen([sys.executable, os.path.join(HERE, "fixtures", "fake_sim.py"),
                                "--port", str(port)], stdout=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            urllib.request.urlopen(base + "/status", timeout=0.5).read()
            return process, base
        except (urllib.error.URLError, OSError):
            time.sleep(0.1)
    process.terminate()
    raise SetupError("fixture simulator did not start within 5 seconds")


def run(base_url, fresh):
    client = Client(base_url)
    ctx = Context(client, fresh)
    failures = 0
    for name, check in CHECKS:
        client.trace.clear()
        try:
            check(ctx)
            print(f"PASS  {name}")
        except CheckFailure as error:
            failures += 1
            print(f"FAIL  {name}\n    {error}")
            print("    exchanges:")
            for item in client.trace[-8:]:
                print(f"      {item['request']} sent={item['sent']} -> {item['http']} {item['received']}")
    print(f"\n{len(CHECKS) - failures}/{len(CHECKS)} checks passed against {base_url}")
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", default=DEFAULT_URL,
                        help="simulator URL (default: $QA_SIM_URL or http://127.0.0.1:8765)")
    parser.add_argument("--fresh", action="store_true",
                        help="also require the exact startup state (use right after starting a new simulator)")
    parser.add_argument("--use-fixture", action="store_true",
                        help="start the disposable fixtures/fake_sim.py on a free port and test it")
    args = parser.parse_args()
    process = None
    try:
        if args.use_fixture:
            process, base = start_fixture()
            args.fresh = True
        else:
            base = validate_base_url(args.base_url)
        return run(base, args.fresh)
    except SetupError as error:
        print(f"SETUP ERROR: {error}", file=sys.stderr)
        return 2
    finally:
        if process:
            process.terminate()
            process.wait(timeout=5)


if __name__ == "__main__":
    sys.exit(main())
