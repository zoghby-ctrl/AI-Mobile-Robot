import assert from "node:assert/strict";
import { test } from "node:test";
import { setTimeout as tick } from "node:timers/promises";
import { FaceLink } from "./web/face-link.mjs";

function fixture() {
  const port = new EventTarget();
  const calls = [];
  const states = [];
  const writer = {
    write: async (data) => {
      assert.equal(data.length, 1);
      calls.push(String.fromCharCode(data[0]));
    },
    releaseLock: () => calls.push("release"),
  };
  port.writable = { getWriter: () => writer };
  port.open = async (options) => calls.push(options);
  port.close = async () => calls.push("close");
  const serial = { requestPort: async () => port };
  const face = new FaceLink(serial, (state) => states.push(state), 0);
  return { face, port, calls, states, writer, serial };
}

test("no USB access before opt-in, only mode bytes thereafter, idle on release", async () => {
  const { face, calls, states } = fixture();
  face.update({ thinking: true });
  assert.deepEqual(calls, []);
  await face.connect();
  face.update({ listening: true });
  await tick(1);
  face.update({ listening: true });
  face.update({ thinking: true });
  face.update({ speaking: true });
  face.update({ text: "B!0", action: "stop" });
  await tick(1);
  await face.disconnect();
  face.update({ thinking: true });
  assert.deepEqual(calls, [{ baudRate: 115200 }, "L", "T", "S", "I", "I", "release", "close"]);
  assert.deepEqual(states, ["choosing", "starting", "connected", "closing", "idle"]);
});

test("cancelled chooser and busy port leave the demo usable", async () => {
  const { face, serial, calls, port, states } = fixture();
  serial.requestPort = async () => { throw new DOMException("cancelled", "NotFoundError"); };
  await face.connect();
  assert.equal(states.at(-1), "idle");
  serial.requestPort = async () => port;
  port.open = async () => { throw new Error("in use"); };
  await face.connect();
  assert.equal(states.at(-1), "failed");
  assert.deepEqual(calls, []);
});

test("a disconnected device cannot receive a delayed boot write", async () => {
  const { face, port, calls, states } = fixture();
  await face.connect();
  port.dispatchEvent(new Event("disconnect"));
  await tick(1);
  assert.deepEqual(calls, [{ baudRate: 115200 }, "release", "close"]);
  assert.equal(states.at(-1), "lost");
});

test("write failure releases USB and does not replay queued changes", async () => {
  const { face, calls, writer, states } = fixture();
  await face.connect();
  await tick(1);
  writer.write = async () => {
    calls.push("failed");
    throw new Error("USB lost");
  };
  face.update({ thinking: true });
  face.update({ speaking: true });
  await tick(1);
  assert.deepEqual(calls, [{ baudRate: 115200 }, "I", "failed", "release", "close"]);
  assert.equal(states.at(-1), "lost");
});
