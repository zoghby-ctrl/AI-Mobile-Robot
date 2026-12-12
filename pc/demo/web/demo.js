import { FaceLink } from "./face-link.mjs";
import { Studio } from "./studio.mjs";

const stage = document.querySelector("#stage");
const studio = new Studio(stage);
const app = document.querySelector("main");
const panel = document.querySelector(".panel");
const clear = document.querySelector("#clear-chat");
const welcome = document.querySelector("#welcome");
const more = document.querySelector("#more");
const expand = document.querySelector("#expand");
const transcript = document.querySelector("#transcript");
const form = document.querySelector("#ask-form");
const input = document.querySelector("#phrase");
const send = document.querySelector("#send");
const speak = document.querySelector("#speak");
const voiceHelp = document.querySelector("#voice-help");
const readAloud = document.querySelector("#read-aloud");
const voiceOption = document.querySelector("#read-aloud-option");
const exampleButtons = Array.from(document.querySelectorAll("[data-phrase]"));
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
  if (value) showSheet(null);
  app.classList.toggle("expanded", value);
  expand.setAttribute("aria-pressed", String(value));
  expand.querySelector("use").setAttribute("href", value ? "#i-collapse" : "#i-expand");
  expand.title = value ? "Restore conversation" : "Expand preview";
  expand.setAttribute("aria-label", expand.title);
}
expand.addEventListener("click", () => enlarge(!app.classList.contains("expanded")));

const tabs = Array.from(document.querySelectorAll("#guide-open, #settings-open, #route-open"));
function showSheet(active) {
  for (const tab of tabs) {
    const sheet = document.getElementById(tab.getAttribute("aria-controls"));
    sheet.hidden = tab !== active;
    tab.setAttribute("aria-expanded", String(tab === active));
  }
  for (const child of panel.children) {
    if (!child.classList.contains("sheet")) child.inert = Boolean(active);
  }
  if (active) {
    enlarge(false);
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
  if (app.classList.contains("expanded")) enlarge(false);
  else panel.querySelector(".sheet:not([hidden]) [data-close]")?.click();
});
function extraPrompts(open) {
  more.setAttribute("aria-expanded", String(open));
  more.firstChild.textContent = open ? "Show less " : "Show more ";
  more.querySelector("use").setAttribute("href", open ? "#i-minus" : "#i-plus");
  for (const button of document.querySelectorAll(".extra")) button.hidden = !open;
}
more.addEventListener("click", () => extraPrompts(more.getAttribute("aria-expanded") !== "true"));
clear.addEventListener("click", () => {
  cancelReply();
  chatHistory.length = 0;
  transcript.replaceChildren();
  transcript.hidden = true;
  welcome.hidden = false;
  clear.disabled = true;
  showFlow("Waiting", "Waiting", "Waiting", "Send a message to see how the demo handles it.");
  input.focus({ preventScroll: true });
});

function displayLinkState(state) {
  const notes = {
    idle: "Optional · DevKit face only",
    choosing: "Select the RobotController port.",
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
if (navigator.serial?.requestPort) {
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

function wave() {
  cancelWave();
  studio.wave(true);
  waveTimer = setTimeout(cancelWave, 1450);
}

function setBusy(value) {
  busy = value;
  renderConversationControls();
  form.setAttribute("aria-busy", String(value));
}

function renderConversationControls() {
  face.update({ listening, thinking: busy, speaking });
  studio.update({ listening, thinking: busy, speaking });
  clear.disabled = busy || listening || transcript.hidden;
  send.disabled = busy || listening;
  speak.disabled = !micAvailable || busy;
  for (const button of exampleButtons) button.disabled = busy || listening;
  speak.setAttribute("aria-pressed", String(listening));
  setText("#speak-label", listening ? "وقف التسجيل" : "اتكلم");
  speak.title = voiceNote;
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
      label: `LOCAL AI · ${result.latency_ms} ms`,
      route: "Question to local AI",
      result: "Model replied",
    };
  }
  if (result.backend === "fallback") {
    return {
      label: "CHAT FALLBACK",
      route: "Fallback",
      result: "Offline response",
      type: "note",
    };
  }
  return {
    label: "OFFLINE EXAMPLE",
    route: "Question to demo",
    result: "Offline response",
  };
}

function cancelReply() {
  if (!currentUtterance) return;
  currentUtterance = null;
  speaking = false;
  speech.cancel();
  renderConversationControls();
}

function readReply(text) {
  if (!egyptianVoice || !speech || !readAloud.checked || !text) return;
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
  if (busy || listening || !text) return;
  extraPrompts(false);
  const ticket = generation;
  const inputLabel = {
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
  const pending = message("REQUEST IN PROGRESS", "ثانية واحدة…", "pending");
  try {
    const result = await request("/api/ask", {
      text,
      simulate_timeout: timeoutSwitch.checked,
      history: chatHistory.slice(-4),
    });
    const presentation = resultPresentation(result);
    if (ticket === generation && result.accepted) {
      if (matchMedia("(max-width: 920px)").matches && result.action !== "stop") window.scrollTo(0, 0);
      if (result.action === "gesture") wave();
    }
    if (result.accepted && result.action === "stop") cancelWave();
    const display = result.reason
      ? `${result.text} (${result.reason})`
      : result.text;
    message(presentation.label, display, presentation.type);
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
    if (ticket === generation) readReply(result.text);
  } catch (error) {
    message("DEMO", error.message, "note");
    showFlow(inputLabel, "Request failed", "No response", error.message);
  } finally {
    pending.remove();
    stage.classList.remove("is-processing");
    setBusy(false);
    await refreshStatus();
  }
}

function setupSpeech() {
  voiceNote =
    "Voice input is unavailable in this browser. You can still type in Egyptian Arabic.";
  if (!Recognition) return;
  let recognition;
  try {
    recognition = new Recognition();
  } catch {
    return;
  }
  micAvailable = true;
  voiceNote =
    "Dictation may send audio to your browser’s speech provider. Review the transcript before sending.";
  recognition.lang = "ar-EG";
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
    if (voiceNote === "Listening in Egyptian Arabic…") {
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
      recognition.start();
      listening = true;
      voiceNote = "Listening in Egyptian Arabic…";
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
  const selectedVoice = matches.find(({ localService }) => localService) || matches[0] || null;
  // A missing local voice must never silently switch an opted-in user to remote synthesis.
  if (selectedVoice !== egyptianVoice) readAloud.checked = false;
  egyptianVoice = selectedVoice;
  voiceOption.hidden = !egyptianVoice;
  document.querySelector("#no-voice").hidden = Boolean(egyptianVoice);
  setText("#read-aloud-label", egyptianVoice?.localService
    ? "Read replies aloud"
    : "Read aloud · Sends text to speech provider");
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
  studio.update({ moving: Boolean(status?.moving), happy: status?.emotion === "happy" });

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
    "built-in": "Built-in simulator",
  };
  setText(
    "#source",
    sourceLabels[status?.simulator_source] ?? "Simulator status unavailable",
  );

  let modelLabel = "Disconnected";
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
          ? { gesture: "Wave", set_emotion: "Smile" }[status.last_action] ?? status.last_action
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
for (const button of exampleButtons) {
  button.addEventListener("click", () => ask(button.dataset.phrase, "example"));
}
linkLoss.addEventListener("click", showLinkLoss);
reconnect.addEventListener("click", restoreLink);
returnLink.addEventListener("click", restoreLink);
timeoutSwitch.addEventListener("change", () => {
  document.querySelector("#guide-open").toggleAttribute("data-timeout", timeoutSwitch.checked);
});
readAloud.addEventListener("change", () => {
  if (!readAloud.checked) cancelReply();
});
stop.addEventListener("click", async () => {
  generation++;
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
setupSpeech();
updateVoices();
speech?.addEventListener?.("voiceschanged", updateVoices);
renderConversationControls();
poll();
