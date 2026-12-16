import { Conversation } from "./conversation.mjs";
import { FaceLink } from "./face-link.mjs";
import { LocalAudio } from "./voice.mjs";
import { hardwareTour } from "./hardware.mjs";
import { Studio } from "./studio.mjs";

const website = document.documentElement.hasAttribute("data-hosted") ? await import("./site.mjs") : null;
const stage = document.querySelector("#stage");
const studio = new Studio(stage);
const app = document.querySelector("main");
const panel = document.querySelector(".panel");
const clear = document.querySelector("#clear-chat");
const welcome = document.querySelector("#welcome");
const expand = document.querySelector("#expand");
const transcript = document.querySelector("#transcript");
const form = document.querySelector("#ask-form");
const input = document.querySelector("#phrase");
const send = document.querySelector("#send");
const speak = document.querySelector("#speak");
const voiceHelp = document.querySelector("#voice-help");
const readAloud = document.querySelector("#read-aloud");
const voiceOption = document.querySelector("#read-aloud-option");
let browserRecognition, session = null, hosted = false;
const talk = document.querySelector("#talk");
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));

async function conversationTurn(pcm, signal, received) {
  const response = typeof pcm === "string" ? null : await fetch("/api/transcribe", {
    method: "POST", signal, body: pcm.buffer,
    headers: { "Content-Type": "application/octet-stream", "X-Speech-Language": "auto", "X-Prompt-Group": group },
  });
  const result = response ? await response.json() : {text: pcm};
  received();
  if (response && !response.ok) throw new Error(result.error || "Speech unavailable.");
  if (signal.aborted || !result.text?.trim()) return "";
  listening = false;
  await ask(result.text, "conversation");
  while (!signal.aborted && activeReplay) await delay(80);
  return result.text;
}

talk.addEventListener("click", () => {
  if (session) return session.stop();
  if (hosted && !window.confirm("Hands-free mode sends each utterance to Cloudflare for transcription and automatically submits it to the simulator. Choose End chat to stop. Continue?")) return;
  audio.unlock();
  cancelReply();
  readAloud.checked = true;
  talk.setAttribute("aria-pressed", "true");
  setText("#talk span", "End chat");
  session = new Conversation(conversationTurn, note => {
    listening = true;
    voiceNote = note;
    renderConversationControls();
  }, note => {
    session = null;
    generation++;
    listening = false;
    voiceNote = note;
    talk.setAttribute("aria-pressed", "false");
    setText("#talk span", "Start talking");
    cancelReply();
    panel.style.removeProperty("--level");
  }, level => panel.style.setProperty("--level", level.toFixed(2)));
  session.start();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) session?.stop("Conversation paused while the tab was hidden.");
});
const timeoutSwitch = document.querySelector("#timeout");
const heartbeat = document.querySelector("#heartbeat");
const linkLoss = document.querySelector("#link-loss");
const reconnect = document.querySelector("#reconnect");
const returnLink = document.querySelector("#return-link");
const stop = document.querySelector("#stop");
const oledButton = document.querySelector("#oled-link");
const oledControls = document.querySelector("#oled-controls");
let busy = false;
let changingLink = false;
let currentStatus = null;
let waveTimer = 0;
let generation = 0;
let listening = false;
let inputSource = "typed";
let egyptianVoice = null;
let currentUtterance = null;
let speaking = false;
let voiceNote = "";
const chatHistory = [];
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const speech = window.speechSynthesis;
let micAvailable = false;

function enlarge(value) {
  if (value && document.querySelector("#parts").hidden) showSheet(null);
  app.classList.toggle("expanded", value);
  expand.setAttribute("aria-pressed", String(value));
  expand.querySelector("use").setAttribute("href", value ? "#i-collapse" : "#i-expand");
  expand.title = value ? "Restore conversation" : "Expand preview";
  expand.setAttribute("aria-label", expand.title);
}
expand.addEventListener("click", () => enlarge(!app.classList.contains("expanded")));

const partsOpen = document.getElementById("parts-open");
let tour;
const tabs = Array.from(document.querySelectorAll("#guide-open, #settings-open, #route-open, #parts-open"));
function showSheet(active) {
  stopSample();
  if (partsOpen.getAttribute("aria-expanded") === "true" && active !== partsOpen) tour?.close();
  for (const tab of tabs) {
    const sheet = document.getElementById(tab.getAttribute("aria-controls"));
    sheet.hidden = tab !== active;
    tab.setAttribute("aria-expanded", String(tab === active));
  }
  for (const child of panel.children) {
    if (!child.classList.contains("sheet")) child.inert = Boolean(active);
  }
  if (active) {
    session?.stop();
    enlarge(false);
    if (active === partsOpen) {
      tour?.open();
      if (matchMedia("(max-width: 920px)").matches) window.scrollTo(0,0);
      panel.querySelector("#parts [data-close]").focus({preventScroll:true});
      return;
    }
    if (matchMedia("(max-width: 920px)").matches) panel.scrollIntoView({block:"start"});
    panel.querySelector(".sheet:not([hidden]) [data-close]").focus({preventScroll:true});
  }
}
for (const tab of tabs) {
  tab.addEventListener("click", () => showSheet(tab.getAttribute("aria-expanded") === "true" ? null : tab));
  const sheet = document.getElementById(tab.getAttribute("aria-controls"));
  sheet.querySelector("[data-close]").addEventListener("click", () => {
    showSheet(null);
    tab.focus({preventScroll:true});
  });
}
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (session) session.stop();
  else if (app.classList.contains("expanded")) enlarge(false);
  else panel.querySelector(".sheet:not([hidden]) [data-close]")?.click();
});
const promptBox = document.querySelector("#prompts");
const languageButtons = document.querySelectorAll("[data-lang]");
const groupButtons = document.querySelectorAll("[data-group]");
const voiceToggle = document.querySelector("#voice-toggle");
const audio = new LocalAudio();
let prompts, localPlayback = false, activeReplay = null;
let language = "ar", group = "actions", lastGesture = "Move hand";
const icons = {
  actions: ["wave", "smile", "greet", "think", "confused", "alert", "sad", "reset"],
  present: ["book", "face", "wave", "mic", "wifi", "route", "chat", "terminal"],
  project: ["cube", "drive", "face", "cube", "terminal", "speed", "camera", "sound"],
};
// Keep long questions legible on two narrow columns. Submit the full prepared phrase.
const shortLabels = {
  present: ["Present the project", "Who are you?", "What can you do?", "Speech recognition", "Offline mode", "Connection loss", "How you answer", "Where is the AI?"],
  project: ["Why simulate?", "Real movement", "Robot colors", "Printed parts", "Controller boards", "Distance sensor", "Camera", "Robot voice"],
};

function icon(id) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(ns, "use");
  use.setAttribute("href", "#i-" + id);
  svg.append(use);
  return svg;
}

function renderPrompts() {
  const en = language === "en";
  for (const b of groupButtons) b.setAttribute("aria-pressed", String(b.dataset.group === group));
  for (const b of languageButtons) b.setAttribute("aria-pressed", String(b.dataset.lang === language));
  promptBox.lang = input.lang = welcome.lang = en ? "en" : "ar-EG";
  promptBox.dir = welcome.dir = en ? "ltr" : "rtl";
  input.placeholder = en ? "Type a message…" : "اكتب رسالتك هنا…";
  send.lang = form.querySelector("label").lang = document.querySelector("#speak-label").lang = input.lang;
  send.setAttribute("aria-label", en ? "Send" : "إرسال");
  form.querySelector("label").textContent = en ? "Ask a question or enter a command" : "اكتب سؤالك أو قول عايز الروبوت يعمل إيه";
  for (const child of welcome.querySelectorAll("h3, p")) {
    child.lang = welcome.lang;
    child.dir = welcome.dir;
  }
  setText("#welcome h3", en ? "What shall we try?" : "أهلاً! تحب نجرّب إيه؟");
  setText("#welcome p", en ? "Speak in English or pick a prompt below." : "اتكلّم بالمصري أو اختار أمر من تحت.");
  if (!prompts) return;
  promptBox.replaceChildren();
  for (const [i, pair] of prompts[group].entries()) {
    const phrase = pair[en ? 1 : 0];
    const b = document.createElement("button");
    b.dataset.phrase = b.title = phrase;
    b.disabled = busy || listening;
    b.append(icon(icons[group][i]), (en && shortLabels[group]?.[i]) || phrase);
    b.addEventListener("click", () => session ? session.submit(phrase) : ask(phrase, "example"));
    promptBox.append(b);
  }
  renderConversationControls();
}

for (const b of groupButtons) b.addEventListener("click", () => {
  group = b.dataset.group;
  renderPrompts();
});
for (const b of languageButtons) b.addEventListener("click", () => {
  language = b.dataset.lang;
  if (!session) voiceNote = "";
  renderPrompts();
});

const promptToggle = document.querySelector("#toggle-prompts");
promptToggle.addEventListener("click", () => {
  const area = document.querySelector(".suggestions");
  area.hidden = !area.hidden;
  promptToggle.setAttribute("aria-expanded", String(!area.hidden));
  promptToggle.querySelector("use").setAttribute("href", area.hidden ? "#i-plus" : "#i-minus");
  setText("#toggle-prompts span", area.hidden ? "Show prompts" : "Hide prompts");
  transcript.scrollTop = transcript.scrollHeight;
});
clear.addEventListener("click", () => {
  if (studio.focus) studio.showView("default");
  cancelReply();
  voiceNote = "";
  chatHistory.length = 0;
  transcript.replaceChildren();
  transcript.hidden = true;
  welcome.hidden = false;
  renderConversationControls();
  showFlow("Waiting", "Waiting", "Waiting", "Send a message to see how the demo handles it.");
  input.focus({ preventScroll: true });
});

function displayLinkState(state) {
  const notes = {
    idle: "Optional · DevKit face only",
    choosing: "Select the RobotDirect port.",
    starting: "Waiting for the DevKit…",
    connected: "OLED linked · Face only",
    closing: "Releasing USB port…",
    lost: "OLED disconnected. Check the cable.",
    failed: "Port unavailable. Close Serial Monitor and the voice app.",
  };
  const active = state === "starting" || state === "connected";
  oledButton.disabled = state === "choosing" || state === "closing";
  oledControls.classList.toggle("linked", active);
  setText("#oled-link", active ? "Disconnect OLED" : "Connect OLED via USB");
  setText("#oled-note", notes[state]);
}

const face = new FaceLink(navigator.serial, displayLinkState);
if (!website && navigator.serial?.requestPort) {
  oledControls.hidden = false;
  document.querySelector("#no-serial").hidden = true;
  oledButton.addEventListener("click", () => {
    if (face.link) face.disconnect();
    else face.connect();
  });
  window.addEventListener("pagehide", () => face.disconnect());
}

function setText(selector, text) {
  const target = document.querySelector(selector);
  if (target.textContent !== text) target.textContent = text;
}

function message(label, text, type = "incoming") {
  welcome.hidden = true;
  transcript.hidden = false;
  clear.disabled = busy || listening;
  const article = document.createElement("article");
  article.classList.add("message", type);
  const name = document.createElement("span");
  name.className = "message-label";
  name.textContent = label;
  const copy = document.createElement("p");
  copy.dir = "auto";
  if (/[\u0600-\u06ff]/u.test(text)) copy.lang = "ar-eg";
  copy.textContent = text;
  article.append(name, copy);
  transcript.append(article);
  while (transcript.children.length > 80) transcript.firstElementChild.remove();
  transcript.scrollTop = transcript.scrollHeight;
  return article;
}

async function request(path, payload) {
  if (website) return website.request(path, payload);
  const options =
    payload === undefined
      ? {}
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        };
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), path === "/api/ask" ? 20000 : 4000);
  try {
    const response = await fetch(path, { ...options, signal: controller.signal });
    const data = await response.json();
    if (!response.ok)
      throw new Error(data.error || "The local demo service did not respond.");
    return data;
  } catch (error) {
    if (error.name === "AbortError")
      throw new Error("Request timed out. Check the simulator status before retrying.");
    throw error;
  } finally {
    clearTimeout(timer);
  }
}

function cancelWave() {
  clearTimeout(waveTimer);
  studio.wave(false);
}

function wave(gesture) {
  cancelWave();
  lastGesture = gesture === "greeting" ? "Greeting" : "Move hand";
  studio.wave(true, gesture);
  waveTimer = setTimeout(cancelWave, 1450);
}

function setBusy(value) {
  busy = value;
  renderConversationControls();
  form.setAttribute("aria-busy", String(value));
}

function renderConversationControls() {
  const mode = !session ? "Conversation" : speaking ? "Speaking" :
    busy ? "Thinking" : session.ready ? "Listening" :
    voiceNote.startsWith("Transcribing") ? "Transcribing" : "Connecting";
  setText("#chat-title", mode);
  face.update({ listening, thinking: busy, speaking });
  studio.update({ listening, thinking: busy, speaking });
  talk.disabled = !session && (busy || listening);
  clear.disabled = Boolean(session) || busy || listening || transcript.hidden;
  send.disabled = Boolean(session) || busy || listening;
  speak.disabled = Boolean(session) || !micAvailable || busy || (listening && Boolean(audio.capture) && !audio.finishInput);
  for (const replay of transcript.querySelectorAll(".replay")) replay.disabled = Boolean(session) || listening || busy;
  input.readOnly = Boolean(session) || listening;
  for (const button of promptBox.children) button.disabled = session ? !session.ready : busy || listening;
  for (const button of [...languageButtons, ...groupButtons]) button.disabled = listening && !session;
  showVoiceControl();
  speak.setAttribute("aria-pressed", String(listening));
  setText("#speak-label", language === "en" ? (listening ? "Finish recording" : "Record in English") : (listening ? "وقف التسجيل" : "اتكلم"));
  speak.title = voiceNote || (language === "en" ? "Record in English" : "Record in Egyptian Arabic");
  const note = voiceNote.startsWith("Dictation may") ? "" : voiceNote;
  if (voiceHelp.textContent !== note) voiceHelp.textContent = note;
}

function routeStage(id, label, state) {
  const step = document.querySelector(id);
  step.dataset.state = state;
  step.querySelector("strong").textContent = label;
}

function showFlow(inputLabel, routing, result, note, pending = false) {
  routeStage("#route-input", inputLabel, "done");
  routeStage("#route-check", routing, pending ? "active" : "done");
  routeStage("#route-result", result, pending ? "waiting" : "done");
  setText("#route-note", note);
}

function resultPresentation(result) {
  if (result.accepted === false) {
    return {
      label: "COMMAND REJECTED",
      route: "Robot command",
      result: "Rejected",
      type: "note",
    };
  }
  if (result.kind === "command") {
    return {
      label: "SIMULATOR ACTION",
      route: "Robot command",
      result: "Action accepted",
    };
  }
  if (result.kind === "clarify") {
    return {
      label: "CLARIFICATION",
      route: "Clarification",
      result: "No action",
    };
  }
  if (result.backend === "ollama") {
    return {
      label: `${result.model === "qwen3:4b-instruct-2507-q4_K_M" ? "QWEN INSTRUCT" : "LOCAL AI"} · ${result.latency_ms} ms`,
      route: "Question to local AI",
      result: "Model replied",
    };
  }
  if (result.backend === "fallback") {
    return {
      label: "CHAT FALLBACK",
      route: "Fallback",
      result: website ? "Prepared reply" : "Offline response",
      type: "note",
    };
  }
  return {
    label: "PROJECT Q&A",
    route: "Question to demo",
    result: website ? "Prepared reply" : "Offline response",
  };
}

function cancelReply() {
  audio.stop();
  if (activeReplay) {
    activeReplay.setAttribute("aria-pressed", "false");
    activeReplay.title = "Play reply";
    activeReplay = null;
  }
  const previous = currentUtterance;
  currentUtterance = null;
  if (previous) speech.cancel();
  speaking = false;
  renderConversationControls();
}

function readReply(text) {
  if (!egyptianVoice || !speech || !readAloud.checked || !/[ء-ي]/.test(text)) return;
  cancelReply();
  const utterance = new SpeechSynthesisUtterance(text);
  currentUtterance = utterance;
  utterance.lang = "ar-EG";
  utterance.voice = egyptianVoice;
  utterance.addEventListener("start", () => {
    if (currentUtterance !== utterance) return;
    speaking = true;
    renderConversationControls();
  });
  function finish(event) {
    if (currentUtterance !== utterance) return;
    currentUtterance = null;
    speaking = false;
    if (event?.type === "error" && !["interrupted", "canceled"].includes(event.error))
      voiceNote = "Read-aloud failed. The reply is still available above.";
    renderConversationControls();
  }
  utterance.addEventListener("end", finish);
  utterance.addEventListener("error", finish);
  try {
    speech.speak(utterance);
  } catch {
    finish({ type: "error" });
  }
}

async function ask(text, source) {
  text = text.trim();
  if (busy || listening || !text || (session && source !== "conversation")) return;
  voiceNote = source === "conversation" ? "Preparing a reply…" : "";
  if (localPlayback && readAloud.checked) audio.unlock();
  const ticket = generation;
  const inputLabel = {
    conversation: "Hands-free microphone",
    voice: "Speech transcript",
    "edited voice": "Edited transcript",
    example: "Sample input",
    typed: "Typed message",
  }[source];
  cancelReply();
  setBusy(true);
  message("YOU", text, "outgoing");
  showFlow(
    inputLabel,
    "Request sent",
    "Waiting",
    "The demo is handling your request.",
    true,
  );
  stage.classList.add("is-processing");
  const pending = message("REQUEST IN PROGRESS", language === "ar" ? "ثانية واحدة…" : "One moment…", "pending");
  try {
    const result = await request("/api/ask", {
      text,
      ...(website && !audition.hidden ? {voice: demoVoice.value} : {}),
      simulate_timeout: timeoutSwitch.checked,
      history: chatHistory.slice(-4),
    });
    if (source === "conversation" && ticket !== generation) return;
    if (ticket === generation) {
      if (result.topic === "camera") studio.showView("lens");
      else if (studio.focus || studio.selectedView === "lens") studio.showView("default");
    }
    const presentation = resultPresentation(result);
    if (ticket === generation && result.accepted) {
      if (matchMedia("(max-width: 920px)").matches && result.action !== "stop") window.scrollTo(0, 0);
      if (result.action === "gesture") wave(result.args.gesture);
      else cancelWave();
    }
    if (result.accepted && result.action === "stop") cancelWave();
    // Keep speech-friendly letter spacing out of hardware names on screen.
    const caption = result.text.replaceAll("E S P 32 camera board", "ESP32-CAM board")
      .replaceAll("E S P 32", "ESP32").replaceAll("O L E D", "OLED")
      .replaceAll("إي إس بي اتنين وتلاتين كام", "ESP32-CAM");
    const display = result.reason ? `${caption} (${result.reason})` : caption;
    const article = message(presentation.label, display, presentation.type);
    if (result.topic === "camera" && studio.gl) {
      const focus = document.createElement("button");
      focus.className = "show-lens";
      focus.append(icon("camera"), "ESP32-CAM");
      focus.title = "Locate the camera on the model";
      focus.addEventListener("click", () => {
        studio.showView("lens");
        if (matchMedia("(max-width: 920px)").matches) window.scrollTo(0, 0);
      });
      article.append(focus);
    }
    const hardwareId = {boards:"main",distance:"sonar",display:"oled",speaker:"speaker",
      mic:"mic",wheels:"drive",pieces:"explode",camera:"camera",expressions:"oled"}[result.topic];
    if (hardwareId && studio.gl) {
      const partLink = document.createElement("button");
      partLink.className = "show-lens";
      partLink.append(icon("cube"), "Inspect in 3D");
      partLink.addEventListener("click", () => {
        showSheet(partsOpen);
        document.querySelector('[data-tour-lang="'+language+'"]').click();
        document.querySelector('[data-part="'+hardwareId+'"]').click();
      });
      article.append(partLink);
    }
    if (localPlayback && result.speech_id) {
      const replay = document.createElement("button");
      replay.className = "replay";
      replay.title = "Play reply";
      replay.setAttribute("aria-label", "Play or stop this reply");
      replay.setAttribute("aria-pressed", "false");
      replay.append(icon("sound"));
      article.querySelector(".message-label").append(replay);
      replay.addEventListener("click", () => localReply(result.speech_id, replay));
      if (ticket === generation && readAloud.checked) localReply(result.speech_id, replay);
    }
    const note = Array.isArray(result.trace)
      ? result.trace.join(" → ")
      : "Response received from the demo.";
    showFlow(inputLabel, presentation.route, presentation.result, note);
    if (result.backend === "ollama") {
      chatHistory.push(
        { role: "user", content: text.slice(0, 400) },
        { role: "assistant", content: result.text.slice(0, 400) },
      );
      if (chatHistory.length > 4) chatHistory.splice(0, chatHistory.length - 4);
    }
    if (!localPlayback && ticket === generation) readReply(result.text);
  } catch (error) {
    if (source === "conversation") session?.stop("Connection lost. Start talking to retry.");
    message("DEMO", error.message, "note");
    showFlow(inputLabel, "Request failed", "No response", error.message);
  } finally {
    pending.remove();
    stage.classList.remove("is-processing");
    setBusy(false);
    transcript.scrollTop = transcript.scrollHeight;
    await refreshStatus();
  }
}

function showVoiceControl() {
  voiceToggle.hidden = !localPlayback && !egyptianVoice;
  voiceToggle.setAttribute("aria-pressed", String(readAloud.checked));
  voiceToggle.querySelector("use").setAttribute("href", readAloud.checked ? "#i-sound" : "#i-mute");
  setText("#voice-toggle span", speaking && readAloud.checked ? "Speaking…" : readAloud.checked ? "Voice on" : "Voice off");
  voiceToggle.title = readAloud.checked ? "Mute spoken replies" : "Read replies aloud";
}

function localReply(id, replay) {
  const alreadyPlaying = activeReplay === replay;
  cancelReply();
  if (alreadyPlaying || listening) return;
  audio.unlock();
  activeReplay = replay;
  replay.setAttribute("aria-pressed", "true");
  replay.title = "Stop playback";
  audio.play(id, () => {
    speaking = true;
    if (session) voiceNote = "Mic paused while the robot speaks";
    renderConversationControls();
  }, error => {
    if (error && session) return session.stop(error);
    if (error) voiceNote = error;
    cancelReply();
  });
}

function listenLocally() {
  if (listening) {
    audio.finishInput?.();
    return;
  }
  cancelReply();
  listening = true;
  voiceNote = "Waiting for microphone access…";
  audio.listen(language, group, state => {
    voiceNote = state === "recording"
      ? (language === "ar" ? "Listening in Egyptian Arabic · Tap to finish" : "Listening in English · Tap to finish")
      : hosted ? "Transcribing with Cloudflare…" : "Transcribing on this laptop…";
    renderConversationControls();
  }, (phrase, error) => {
    listening = false;
    if (phrase) {
      input.value = phrase;
      inputSource = "voice";
      voiceNote = "Review the transcript, then send.";
      input.focus();
    } else {
      voiceNote = error;
    }
    renderConversationControls();
  });
  renderConversationControls();
}

async function setupVoice() {
  try {
    const options = await request("/api/voice");
    hosted = Boolean(options.hosted);
    prompts = options.prompts;
    localPlayback = options.playback && Boolean(window.AudioContext);
    if (localPlayback) {
      readAloud.checked = true;
      voiceOption.hidden = false;
      document.querySelector("#no-voice").hidden = true;
      setText("#read-aloud-label", hosted ? "Read replies aloud · Recorded voices" : "Read replies aloud · Local voices");
    } else {
      updateVoices();
      speech?.addEventListener?.("voiceschanged", updateVoices);
    }
    if (options.microphone) {
      micAvailable = Boolean(navigator.mediaDevices?.getUserMedia && window.MediaRecorder && window.OfflineAudioContext);
      talk.hidden = !localPlayback || !navigator.mediaDevices?.getUserMedia || !window.AudioWorkletNode;
      if (micAvailable) speak.addEventListener("click", () => {
        if (!hosted || listening || window.confirm("Send this recording to Cloudflare for transcription?")) listenLocally();
      });
      else voiceNote = "Microphone unavailable here. Try Chrome or Edge, or type.";
      setText("#voice-description", "Start talking detects Egyptian Arabic and English and sends each turn automatically. End chat releases the microphone. For review before sending, choose AR or EN and tap the smaller microphone. " +
        (hosted ? "Cloudflare transcribes speech." : "Whisper runs on this computer.") + " " + (options.voices || ""));
    } else {
      setText("#voice-description", "Local Whisper is unavailable. Browser dictation may send audio to the browser provider. You’ll be asked first.");
      setupSpeech();
    }
    renderPrompts();
  } catch {
    voiceNote = "Couldn’t load prompts. Refresh after starting the demo.";
    renderConversationControls();
  }
}

function cancelInput() {
  if (session) return session.stop();
  if (!listening) return;
  audio.cancelInput();
  browserRecognition?.abort();
  listening = false;
  voiceNote = "";
  renderConversationControls();
}

window.addEventListener("pagehide", () => {
  cancelInput();
  cancelReply();
});

function setupSpeech() {
  voiceNote =
    "Voice input is unavailable in this browser. You can still type in Egyptian Arabic.";
  if (!Recognition) return;
  let recognition;
  try {
    browserRecognition = recognition = new Recognition();
  } catch {
    return;
  }
  micAvailable = true;
  voiceNote =
    "Dictation may send audio to your browser’s speech provider. Review the transcript before sending.";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.addEventListener("result", (event) => {
    const result = event.results[event.resultIndex];
    const phrase = result?.[0]?.transcript?.trim();
    if (!result?.isFinal || !phrase) return;
    input.value = phrase.slice(0, 200);
    inputSource = "voice";
    voiceNote = "Transcript ready. Edit it if needed, then send.";
    input.focus();
  });
  recognition.addEventListener("error", (event) => {
    const explanations = {
      "not-allowed":
        "Microphone access was denied. Allow it in the browser or type your message.",
      "audio-capture":
        "The browser could not access a microphone. You can type your message.",
      network:
        "The browser speech service is unreachable. You can type your message.",
      "no-speech":
        "The browser didn’t detect speech. Try again or type your message.",
      aborted:
        "Voice input was cancelled. You can try again or type your message.",
    };
    voiceNote =
      explanations[event.error] ||
      "The browser couldn’t transcribe your voice. You can type your message.";
    renderConversationControls();
  });
  recognition.addEventListener("end", () => {
    listening = false;
    if (voiceNote.startsWith("Listening in")) {
      voiceNote = "No transcript was returned. Try again or type your message.";
    }
    renderConversationControls();
  });
  speak.addEventListener("click", () => {
    if (listening) {
      recognition.stop();
      return;
    }
    if (!speak.dataset.consent) {
      if (!window.confirm("Dictation may send your microphone audio to the browser’s speech provider. Continue?")) return;
      speak.dataset.consent = "yes";
    }
    cancelReply();
    try {
      recognition.lang = language === "ar" ? "ar-EG" : "en-US";
      recognition.start();
      listening = true;
      voiceNote = language === "ar" ? "Listening in Egyptian Arabic…" : "Listening in English…";
    } catch {
      voiceNote =
        "The browser could not start voice input. You can still type your message.";
    }
    renderConversationControls();
  });
}

function updateVoices() {
  if (!speech || !window.SpeechSynthesisUtterance) return;
  const matches = speech
    .getVoices()
    .filter(({ lang }) => lang.toLowerCase().replace("_", "-") === "ar-eg");
  const selectedVoice = matches.find(({ localService }) => localService) || null;
  // A missing local voice must never silently switch an opted-in user to remote synthesis.
  if (selectedVoice !== egyptianVoice) readAloud.checked = false;
  egyptianVoice = selectedVoice;
  voiceOption.hidden = !egyptianVoice;
  document.querySelector("#no-voice").hidden = Boolean(egyptianVoice);
  setText("#read-aloud-label", "Read Arabic aloud · Browser voice");
  showVoiceControl();
}

function renderControls() {
  const builtIn = currentStatus?.simulator_source === "built-in";
  linkLoss.disabled =
    !builtIn || changingLink || currentStatus.heartbeat_paused;
  linkLoss.title = currentStatus && !builtIn ? "Available in the built-in preview" : "";
  reconnect.disabled =
    !currentStatus ||
    changingLink ||
    !currentStatus.heartbeat_paused ||
    currentStatus.heartbeat_ok;
  returnLink.hidden = reconnect.disabled || !document.querySelector("#guide").hidden;
}

function renderStatus(status) {
  currentStatus = status;
  const simulatorAvailable = status?.simulator_available;
  const lost = Boolean(simulatorAvailable && !status.heartbeat_ok);
  stage.classList.toggle("is-moving", Boolean(status?.moving));
  stage.classList.toggle("is-lost", lost);
  studio.update({ moving: Boolean(status?.moving), emotion: status?.emotion || "idle" });

  heartbeat.classList.toggle("good", Boolean(status?.heartbeat_ok));
  heartbeat.classList.toggle("warn", !simulatorAvailable || lost);
  let heartbeatLabel = "Demo disconnected";
  if (status) {
    heartbeatLabel = status.simulator_error === "invalid" ? "Invalid status" : "Simulator unavailable";
    if (simulatorAvailable) {
      heartbeatLabel = lost ? "Heartbeat lost" : "Heartbeat live";
    }
  }
  setText("#heartbeat", heartbeatLabel);

  const sourceLabels = {
    external: "Team simulator · Loopback",
    "built-in": website ? "Browser simulator" : "Built-in simulator",
  };
  setText(
    "#source",
    sourceLabels[status?.simulator_source] ?? "Simulator status unavailable",
  );

  let modelLabel = "Disconnected";
  if (status?.chat_mode === "web") modelLabel = "Web demo";
  if (status?.chat_mode === "offline") modelLabel = "Offline";
  if (status?.chat_mode === "ollama") {
    modelLabel =
      {
        warming: "Starting local AI",
        ready: "Local AI ready",
        unavailable: "AI unavailable · Fallback",
        offline: "Offline examples",
      }[status.model_state] || "Local AI configured";
  }
  setText("#chat-mode", modelLabel);
  document
    .querySelector("#chat-mode")
    .classList.toggle("good", status?.model_state === "ready");
  setText(
    "#drive-value",
    !simulatorAvailable ? "—" : status.moving ? "Moving" : "Stopped",
  );
  setText(
    "#speed-value",
    typeof status?.linear_mps === "number"
      ? `${status.linear_mps.toFixed(2)} m/s`
      : "—",
  );
  setText(
    "#action-value",
    typeof status?.last_action === "string"
      ? (status.simulator_source === "built-in"
          ? { gesture: lastGesture, set_emotion: status.emotion === "happy" ? "Smile" : status.emotion }[status.last_action] ?? status.last_action
          : status.last_action.replaceAll("_", " "))
      : "—",
  );
  setText(
    "#face-label",
    typeof status?.emotion === "string" ? status.emotion : "—",
  );

  let note = "Wheels are idle";
  if (!status) note = "Start the local demo to reconnect";
  else if (status.simulator_error === "invalid") note = "Waiting for a valid simulator reply";
  else if (!simulatorAvailable) note = "Waiting for the standalone simulator";
  else if (status.moving) note = "Simulated wheels moving";
  else if (status.last_action === "stop") note = "Stop command applied";
  else if (lost && status.heartbeat_paused)
    note = "Watchdog stopped simulated wheels";
  else if (status.stop_reason === "heartbeat-lost")
    note = "Link restored · Wheels stopped";
  else if (status.stop_reason === "command-expired")
    note = "Movement command expired";
  setText("#motion-note", note);
  document.querySelector("#motion-note").hidden = Boolean(simulatorAvailable && !lost && !status.moving);
  renderControls();
}

let latestRefresh = 0;
async function refreshStatus() {
  const refresh = ++latestRefresh;
  try {
    const status = await request("/api/status");
    if (refresh === latestRefresh) renderStatus(status);
  } catch {
    if (refresh === latestRefresh) renderStatus(null);
  }
}

async function poll() {
  await refreshStatus();
  setTimeout(poll, 250);
}

async function showLinkLoss() {
  showSheet(null);
  if (input.value.trim()) input.focus({preventScroll: true});
  else if (matchMedia("(max-width: 920px)").matches) window.scrollTo(0, 0);
  changingLink = true;
  renderControls();
  try {
    const result = await request("/api/link-loss", {});
    if (!result.accepted)
      throw new Error(`The drive command was rejected: ${result.reason}.`);
    message(
      "REHEARSAL",
      "The simulator is driving forward. The demo has paused the heartbeat. Watch the drive state.",
      "note",
    );
    await refreshStatus();
  } catch (error) {
    message("DEMO", error.message, "note");
  } finally {
    changingLink = false;
    renderControls();
  }
}

async function restoreLink() {
  changingLink = true;
  renderControls();
  try {
    const result = await request("/api/reconnect", {});
    if (!result.accepted)
      throw new Error("Wait for the watchdog to stop the wheels before reconnecting.");
    await refreshStatus();
    showSheet(null);
    message("REHEARSAL", "Heartbeat restored. The wheels are still stopped.");
  } catch (error) {
    message("DEMO", error.message, "note");
  } finally {
    changingLink = false;
    renderControls();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text || busy || listening) return;
  input.value = "";
  const source = inputSource;
  inputSource = "typed";
  ask(text, source);
});
input.addEventListener("input", () => {
  if (inputSource === "voice") inputSource = "edited voice";
});
linkLoss.addEventListener("click", showLinkLoss);
reconnect.addEventListener("click", restoreLink);
returnLink.addEventListener("click", restoreLink);
timeoutSwitch.addEventListener("change", () => {
  document.querySelector("#guide-open").toggleAttribute("data-timeout", timeoutSwitch.checked);
});
readAloud.addEventListener("change", () => {
  if (!readAloud.checked) { session?.stop(); cancelReply(); }
  else if (localPlayback) audio.unlock();
  showVoiceControl();
});
voiceToggle.addEventListener("click", () => {
  readAloud.click();
});
stop.addEventListener("click", async () => {
  stopSample();
  generation++;
  cancelInput();
  cancelReply();
  cancelWave();
  try {
    const result = await request("/api/stop", {});
    if (!result.accepted)
      throw new Error(`Stop was rejected: ${result.reason}.`);
    cancelWave();
    cancelReply();
    message("ROBOT COMMAND", "Stop applied to the simulator.");
    await refreshStatus();
  } catch (error) {
    message("DEMO", error.message, "note");
  }
});
tour = hardwareTour(studio, () => showSheet(partsOpen), () => showSheet(null), () => {
  cancelInput();
  cancelReply();
  cancelWave();
});
// Only play the pre-rendered, loudness-matched samples included in this build.
const audition = document.querySelector("#audition");
const demoVoice = document.querySelector("#demo-voice");
const sampleLine = document.querySelector("#sample-line");
const sampleState = document.querySelector("#sample-state");
let sampleTrack = null, sampleTimer, sampleButton;
function stopSample() {
  clearTimeout(sampleTimer);
  if (sampleTrack) {
    sampleTrack.onended = null;
    sampleTrack.pause();
    sampleTrack = null;
  }
  if (sampleButton) {
    sampleButton.textContent = "Play " + sampleButton.dataset.label;
    sampleButton.removeAttribute("aria-pressed");
    sampleButton = null;
  }
  sampleState.textContent = "";
}
if (document.documentElement.hasAttribute("data-audition")) {
  audition.hidden = false;
  if (location.hash === "#yasmin") demoVoice.value = "yasmin";
  demoVoice.onchange = () => {
    stopSample();
    cancelReply();
    sampleState.textContent = demoVoice.selectedOptions[0].text + " selected for this tab.";
  };
  document.addEventListener("visibilitychange", () => { if (document.hidden) stopSample(); });
  sampleLine.onchange = () => {
    stopSample();
    setText("#sample-words", sampleLine.value === "mic"
      ? "جنب العدسة فيه ميكروفون صغير. ده اللي بيلقط صوتك وإنت بتتكلم."
      : "إزيكم يا جماعة؟ أنا الروبوت بتاع الفريق. تحبوا تشوفوني وأنا بسلّم عليكم؟");
  };
  sampleLine.onchange();
  for (const button of audition.querySelectorAll("[data-sample]")) {
    button.dataset.label = button.textContent.slice(5);
    button.onclick = () => {
      const stopping = sampleButton === button;
      stopSample();
      if (stopping) return;
      session?.stop();
      cancelInput();
      cancelReply();
      sampleButton = button;
      button.textContent = "Stop";
      button.setAttribute("aria-pressed","true");
      const both = button.dataset.sample === "both";
      const play = letter => {
        const key = sampleLine.value + "-" + letter;
        const speaker = letter === "a" ? "yasmin" : "keme";
        const track = new Audio(window.ECU_SAMPLES?.[key] || "/speech/ar-" + speaker + "_" + sampleLine.value + ".wav");
        sampleTrack = track;
        sampleState.textContent = "Playing " + letter.toUpperCase();
        track.onended = () => {
          if (track !== sampleTrack) return;
          if (both && letter === "a") sampleTimer = setTimeout(() => play("b"), 750);
          else stopSample();
        };
        track.play().catch(() => {
          if (sampleTrack !== track) return;
          stopSample();
          sampleState.textContent = "Could not play this clip. Try again.";
        });
      };
      play(both ? "a" : button.dataset.sample);
    };
  }
  if (location.hash === "#voices") showSheet(document.querySelector("#settings-open"));
}
setupVoice();
renderConversationControls();
poll();
