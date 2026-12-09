"use strict";

const stage = document.querySelector("#stage");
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
const stop = document.querySelector("#stop");
let busy = false;
let changingLink = false;
let currentStatus = null;
let waveTimer = 0;
let listening = false;
let inputSource = "typed";
let egyptianVoice = null;
let voiceNote = "";
const chatHistory = [];
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const speech = window.speechSynthesis;
let micAvailable = false;

function setText(selector, text) {
  const target = document.querySelector(selector);
  if (target.textContent !== text) target.textContent = text;
}

function message(label, text, type = "incoming") {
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
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok)
    throw new Error(data.error || "The local demo service did not respond.");
  return data;
}

function cancelWave() {
  clearTimeout(waveTimer);
  stage.classList.remove("is-waving");
}

function wave() {
  cancelWave();
  // Restart the animation if someone issues the same gesture twice.
  void stage.offsetWidth;
  stage.classList.add("is-waving");
  waveTimer = setTimeout(cancelWave, 1450);
}

function setBusy(value) {
  busy = value;
  renderConversationControls();
  form.setAttribute("aria-busy", String(value));
}

function renderConversationControls() {
  send.disabled = busy || listening;
  speak.disabled = !micAvailable || busy;
  for (const button of exampleButtons) button.disabled = busy || listening;
  speak.setAttribute("aria-pressed", String(listening));
  setText("#speak-label", listening ? "وقف التسجيل" : "اتكلم");
  if (voiceHelp.textContent !== voiceNote) voiceHelp.textContent = voiceNote;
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

function readReply(text) {
  if (!egyptianVoice || !speech || !readAloud.checked || !text) return;
  speech.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "ar-EG";
  utterance.voice = egyptianVoice;
  utterance.addEventListener("error", (event) => {
    if (event.error === "interrupted" || event.error === "canceled") return;
    voiceNote =
      "The browser could not read this reply aloud. You can still read it above.";
    renderConversationControls();
  });
  speech.speak(utterance);
}

async function ask(text, source) {
  text = text.trim();
  if (busy || listening || !text) return;
  const inputLabel = {
    voice: "Speech transcript",
    "edited voice": "Edited transcript",
    example: "Sample input",
    typed: "Typed message",
  }[source];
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
    if (result.accepted && result.action === "gesture") wave();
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
    readReply(result.text);
  } catch (error) {
    message("DEMO", error.message, "note");
    showFlow(inputLabel, "Request failed", "No response", error.message);
  } finally {
    pending.remove();
    stage.classList.remove("is-processing");
    setBusy(false);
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
    "Voice uses your browser’s speech service. Check the transcript before sending.";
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
    speech?.cancel();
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
  egyptianVoice =
    matches.find(({ localService }) => localService) || matches[0] || null;
  voiceOption.hidden = !egyptianVoice;
  if (!egyptianVoice) readAloud.checked = false;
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
}

function renderStatus(status) {
  currentStatus = status;
  const simulatorAvailable = status?.simulator_available;
  const lost = Boolean(simulatorAvailable && !status.heartbeat_ok);
  stage.classList.toggle("is-moving", Boolean(status?.moving));
  stage.classList.toggle("is-lost", lost);
  stage.classList.toggle("is-happy", status?.emotion === "happy");

  heartbeat.classList.toggle("good", Boolean(status?.heartbeat_ok));
  heartbeat.classList.toggle("warn", !simulatorAvailable || lost);
  let heartbeatLabel = "Demo disconnected";
  if (status) {
    heartbeatLabel = "Simulator unavailable";
    if (simulatorAvailable) {
      heartbeatLabel = lost ? "Heartbeat lost" : "Heartbeat live";
    }
  }
  setText("#heartbeat", heartbeatLabel);

  const sourceLabels = {
    external: "Team simulator · Loopback",
    "built-in": "Built-in laptop simulator",
  };
  setText(
    "#source",
    sourceLabels[status?.simulator_source] ?? "Simulator status unavailable",
  );

  let modelLabel = "Disconnected";
  if (status?.chat_mode === "offline") modelLabel = "Offline examples";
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
      ? status.last_action.replaceAll("_", " ")
      : "—",
  );
  setText(
    "#face-label",
    typeof status?.emotion === "string" ? status.emotion.toUpperCase() : "—",
  );

  let note = "Wheels are idle";
  if (!status) note = "Start the local demo to reconnect";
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
  renderControls();
}

async function poll() {
  try {
    renderStatus(await request("/api/status"));
  } catch {
    renderStatus(null);
  }
  setTimeout(poll, 250);
}

async function showLinkLoss() {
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
    renderStatus(await request("/api/status"));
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
    renderStatus(await request("/api/status"));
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
stop.addEventListener("click", async () => {
  try {
    const result = await request("/api/stop", {});
    if (!result.accepted)
      throw new Error(`Stop was rejected: ${result.reason}.`);
    cancelWave();
    message("ROBOT COMMAND", "Stop applied to the simulator.");
  } catch (error) {
    message("DEMO", error.message, "note");
  }
});
setupSpeech();
updateVoices();
speech?.addEventListener?.("voiceschanged", updateVoices);
renderConversationControls();
poll();
