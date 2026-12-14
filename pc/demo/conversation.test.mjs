import assert from "node:assert/strict";
import test from "node:test";
import { Conversation } from "./web/conversation.mjs";

const quiet = new Int16Array(320);
const spoken = new Int16Array(320).fill(3000);

function listen(t) {
  const turns = [];
  const ends = [];
  const chat = new Conversation(async input => {
    turns.push(input);
    return "hello";
  }, () => {}, note => ends.push(note));
  chat.track = {stop: t.mock.fn()};
  t.after(() => chat.stop());
  chat.resume();
  return {chat, turns, ends};
}

test("Silence and short noises stay local. A pause submits once and mutes input", t => {
  const {chat, turns} = listen(t);
  for (let i = 0; i < 600; i++) chat.frame(i % 40 ? quiet : spoken);
  assert.equal(turns.length, 0);
  for (let i = 0; i < 12; i++) chat.frame(spoken);
  for (let i = 0; i < 36; i++) chat.frame(quiet);
  assert.equal(chat.track.enabled, false);
  assert.equal(chat.ready, false);
  chat.submit("Smile");
  chat.frame(spoken);
  assert.equal(turns.length, 1);
  assert.equal(turns[0].length, (16 + 12 + 36) * 320);
});

test("Continuous speech is capped at eight seconds and stop releases the mic once", t => {
  const {chat, turns, ends} = listen(t);
  for (let i = 0; i < 500; i++) chat.frame(spoken);
  assert.equal(turns.length, 1);
  assert.equal(turns[0].byteLength, 256000);
  chat.stop("done");
  chat.stop();
  chat.resume();
  assert.equal(chat.ready, false);
  assert.equal(chat.track.stop.mock.callCount(), 1);
  assert.deepEqual(ends, ["done"]);
});

test("A prompt discards partial speech and cannot submit twice", async t => {
  const {chat, turns} = listen(t);
  chat.frame(spoken);
  await chat.submit("Smile");
  await chat.submit("Think");
  assert.deepEqual(turns, ["Smile"]);
  assert.equal(chat.frames.length, 0);
  assert.equal(chat.track.enabled, false);
});
