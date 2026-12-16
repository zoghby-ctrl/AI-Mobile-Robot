import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { pathToFileURL } from "node:url";
import worker, { wav64 } from "./worker.mjs";

const directory = process.env.ROBOT_TEST_SITE
  ? pathToFileURL(process.env.ROBOT_TEST_SITE + "/")
  : new URL("../../../build/robot-public/", import.meta.url);
const files = name => readFile(new URL(name, directory));
const data = JSON.parse(await files("catalog.json"));
const originalFetch = globalThis.fetch;
globalThis.fetch = async path => {
  assert.equal(path, "/catalog.json");
  return Response.json(data);
};
const { request } = await import(new URL("site.mjs", directory));
globalThis.fetch = originalFetch;

test("Public build uses the tab simulator, with no USB controls", async () => {
  const html = (await files("index.html")).toString();
  assert.match(html, /<html [^>]*data-hosted/);
  assert.doesNotMatch(html, /id="oled-link"/);
  assert.equal((await files("robot.mesh")).toString("ascii", 0, 4), "ECU1");
});

test("The tour and optional Egyptian voice use only bundled recordings", async () => {
  const html = (await files("index.html")).toString();
  const {parts} = await import(new URL("hardware.mjs", directory));
  assert.equal(parts.length, 18);
  const audio = async name => {
    const clip = await files("speech/" + name);
    assert.equal(clip.toString("ascii", 0, 4), "RIFF", name);
    assert.equal(clip.readUInt32LE(24), 24000, name);
    assert.equal(clip.readUInt16LE(22), 1, name);
  };
  if (html.includes("data-narrated")) {
    for (const part of parts) for (const lang of ["ar", "en"]) await audio(lang+"-tour-"+part.id+".wav");
  }
  assert.equal(html.includes("data-audition"), Boolean(data.yasmin));
  for (const [text, key] of [["سلم علينا","greeting"], ["حرك يدك","wave"], ["ابتسم","happy"],
                             ["قدم المشروع","overview"], ["صوتك","voice"]]) {
    const base = request("/api/ask", {text});
    const alternate = request("/api/ask", {text, voice:"yasmin"});
    assert.equal(alternate.topic, key);
    assert.deepEqual(alternate.args, base.args);
    assert.equal(alternate.text, (data.yasmin || data.ar)[key]);
    assert.equal(alternate.speech_id, "/speech/ar-" + (data.yasmin ? "yasmin_" : "") + key + ".wav");
    await audio(alternate.speech_id.slice(8));
  }
  for (const text of ["Move your hand", "الكاميرا", "ما تتحركش شمال"]) {
    assert.deepEqual(request("/api/ask", {text, voice:"yasmin"}), request("/api/ask", {text}));
  }
  if (data.yasmin) for (const speaker of ["yasmin","keme"]) {
    for (const topic of ["mic","greeting"]) await audio("ar-" + speaker + "_" + topic + ".wav");
  }
});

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

test("Questions and mentions do not run actions", () => {
  for (const text of ["ما تتحركش شمال","حرك يدك؟","“ابتسم”","don't smile","Stop?","smile and stop","‹Stop›","`Smile`"]) {
    assert.notEqual(request("/api/ask",{text}).kind, "command");
  }
});

test("A lost heartbeat stops movement and reconnect never replays it", t => {
  let now = 5000;
  t.mock.method(Date, "now", () => now);
  assert.ok(request("/api/link-loss").accepted);
  now += 999;
  assert.equal(request("/api/status").moving, true);
  assert.equal(request("/api/reconnect").accepted, false);
  now++;
  const expired = request("/api/status");
  assert.equal(expired.heartbeat_ok, false);
  assert.equal(expired.linear_mps, 0);
  assert.ok(request("/api/reconnect").accepted);
  assert.equal(request("/api/status").moving, false);
  assert.ok(request("/api/link-loss").accepted);
  assert.ok(request("/api/stop").accepted);
  assert.equal(request("/api/status").moving, false);
  now += 1000;
  assert.ok(request("/api/reconnect").accepted);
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
