import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import worker, { wav64 } from "./worker.mjs";

const directory = new URL("../../../build/robot-public/", import.meta.url);
const files = name => readFile(new URL(name, directory));
const data = JSON.parse(await files("catalog.json"));
const originalFetch = globalThis.fetch;
globalThis.fetch = async path => {
  assert.equal(path, "/catalog.json");
  return Response.json(data);
};
const { request } = await import("./site.mjs");
globalThis.fetch = originalFetch;

test("The hosted simulator maps every button and every exact English example", async () => {
  const expected = {
    actions: ["wave","happy","greeting","thinking","confused","alert","sad","idle"],
    present: ["overview","identity","capabilities","recognition","offline","watchdog","answers","training"],
    project: ["simulation","mobility","colors","pieces","boards","distance","camera","voice"]
  };
  for (const [group, prompts] of Object.entries(data.prompts)) {
    for (const [n, pair] of prompts.entries()) {
      for (const [index, text] of pair.entries()) {
        const lang = index ? "en" : "ar";
        const r = request("/api/ask",{text});
        assert.equal(r.kind, group === "actions" ? "command" : "chat", text);
        assert.equal(r.text, data[lang][expected[group][n]], text);
        assert.equal(request("/api/status").moving, false);
      }
    }
  }
  for (const [text, topic] of Object.entries(data.exact))
    assert.equal(request("/api/ask",{text}).text, data.en[topic], text);
  for (const lang of ["ar","en"]) {
    for (const topic of Object.keys(data[lang])) {
      const clip = await files("speech/"+lang+"-"+topic+".wav");
      assert.equal(clip.toString("ascii",0,4), "RIFF");
      assert.equal(clip.readUInt32LE(24), 24000);
    }
  }
});

test("Questions and mentions do not run actions. Simulation remains per tab", () => {
  for (const text of ["ما تتحركش شمال","حرك يدك؟","“ابتسم”","don't smile","Stop?","smile and stop"]) {
    assert.notEqual(request("/api/ask",{text}).kind, "command");
  }
  assert.ok(request("/api/link-loss").accepted);
  assert.equal(request("/api/status").moving,true);
  assert.ok(request("/api/stop").accepted);
  assert.equal(request("/api/status").moving,false);
});

test("Whisper only gets bounded mono WAV clips with a valid origin", async () => {
  const origin = "https://demo.invalid";
  const audio = new Int16Array(16000).fill(900).buffer;
  const wav = Buffer.from(wav64(audio),"base64");
  assert.equal(wav.readUInt32LE(24), 16000);
  assert.equal(wav.readUInt32LE(40),32000);
  let calls=0;
  const env = {MIC_LIMIT: {limit:async()=>({success:true})}, AI: {run:async (name,body) => {
    calls++;
    assert.equal(body.language,undefined);
    assert.equal(body.audio,wav64(audio));
    return {text:" حرك يدك "};
  }}};
  const post = (body, from=origin) => worker.fetch(new Request(origin+"/api/transcribe", {
    method:"POST", body, headers:{origin:from,"content-length":String(body.byteLength),
      "content-type":"application/octet-stream","x-speech-language":"auto"}
  }),env);
  assert.equal((await post(audio,"https://other.invalid")).status,403);
  assert.equal((await post(new Uint8Array(256002))).status,400);
  assert.equal((await post(new Uint8Array(32000))).status,200);
  assert.equal((await (await post(audio)).json()).text,"حرك يدك");
  assert.equal(calls,1);
});

test("Short captions on the presentation and project buttons also work as questions", () => {
  const labels = {
    present: ["Present the project", "Who are you?", "What can you do?", "Speech recognition",
      "Offline mode", "Connection loss", "How you answer", "Where is the AI?"],
    project: ["Why simulate?", "Real movement", "Robot colors", "Printed parts",
      "Controller boards", "Distance sensor", "Camera", "Robot voice"],
  };
  for (const group of Object.keys(labels)) {
    for (const [i, text] of labels[group].entries()) {
      const full = data.prompts[group][i][1];
      assert.equal(request("/api/ask", {text}).topic, request("/api/ask", {text: full}).topic, text);
    }
  }
});

test("Camera shorthand and questions use the verified reply, lens and matching voice", () => {
  for (const [lang, phrases] of Object.entries({
    en: ["Camera", "What camera do you use?", "How does the camera work?"],
    ar: ["كاميرا", "الكاميرا", "الكاميرا بتعمل إيه؟"],
  })) {
    for (const text of phrases) {
      const reply = request("/api/ask", {text});
      assert.equal(reply.topic, "camera", text);
      assert.equal(reply.text, data[lang].camera);
      assert.equal(reply.speech_id, "/speech/" + lang + "-camera.wav");
    }
  }
});

test("A short Egyptian phrase misidentified as another language gets one Arabic retry", async () => {
  const origin = "https://demo.invalid";
  const body = new Int16Array(16000).fill(500).buffer;
  const languages = [];
  const result = await worker.fetch(new Request(origin + "/api/transcribe", {
    method:"POST", body, headers:{origin, "content-length":String(body.byteLength),
      "content-type":"application/octet-stream", "x-speech-language":"auto"}
  }), {
    MIC_LIMIT: {limit: async () => ({success:true})},
    AI: {run: async (model, input) => {
      languages.push(input.language);
      return {text: input.language === "ar" ? "حرك يدك." : "Харуга, ядика."};
    }},
  });
  assert.deepEqual(languages, [undefined, "ar"]);
  assert.equal(request("/api/ask", await result.json()).topic, "wave");
});
