"""End-to-end check over real HTTP with real time (about 3 s)."""
import json
import logging
import threading
import time
import urllib.error
import urllib.request

import simulator as s

logging.basicConfig(level=logging.INFO, format="  [sim] %(message)s")
sim = s.Simulator()
server = s.make_server(sim, port=0)
base = f"http://127.0.0.1:{server.server_address[1]}"
threading.Thread(target=server.serve_forever, daemon=True).start()
beating = threading.Event()


def call(path, body=None):
    req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                 method="GET" if body is None else "POST",
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=2) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def heartbeats():
    while True:
        if beating.is_set():
            call("/heartbeat", {})
        time.sleep(0.25)


def command(name, seq, **params):
    return call("/command", {"version": 1, "action": name, "seq": seq,
                             "timestamp_ms": time.time_ns() // 1_000_000,
                             "expires_ms": 1900, **params})


def step(label, got, want):
    ok = got == want
    print(f"{'PASS' if ok else 'FAIL'}  {label}: {got}")
    if not ok:
        print(f"      expected: {want}")
        raise SystemExit(1)


threading.Thread(target=heartbeats, daemon=True).start()
step("startup: no heartbeat, idle", call("/status")[1]["heartbeat_ok"], False)
step("move without heartbeat rejected", command("move", 1, linear_mps=0.2),
     (409, {"accepted": False, "reason": "heartbeat_timeout"}))
beating.set(); time.sleep(0.3)
step("move with heartbeat accepted", command("move", 1, linear_mps=0.2),
     (200, {"accepted": True, "reason": None}))
st = call("/status")[1]
step("status shows motion", (st["moving"], st["linear_mps"], st["last_seq"]), (True, 0.2, 1))
step("duplicate seq rejected", command("move", 1, linear_mps=0.2),
     (409, {"accepted": False, "reason": "duplicate_seq"}))
beating.clear(); time.sleep(1.3)
st = call("/status")[1]
step("heartbeats stopped -> idle", (st["heartbeat_ok"], st["moving"], st["linear_mps"], st["angular_rps"]),
     (False, False, 0.0, 0.0))
beating.set(); time.sleep(0.3)
step("heartbeat back, still idle", call("/status")[1]["moving"], False)
step("fresh command resumes", command("turn", 2, angular_rps=0.6)[0], 200)
step("stop is immediate", (command("stop", 3)[0], call("/status")[1]["moving"]), (200, False))
step("stop did not advance seq", call("/status")[1]["last_seq"], 2)
print("ALL CHECKS PASSED")
server.shutdown()
server.server_close()
