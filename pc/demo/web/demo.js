"use strict";

const stage = document.querySelector("#stage");
const transcript = document.querySelector("#transcript");
const form = document.querySelector("#ask-form");
const input = document.querySelector("#phrase");
const send = document.querySelector("#send");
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
  if (/[\u0600-\u06ff]/u.test(text)) copy.lang = "ar";
  copy.textContent = text;
  article.append(name, copy);
  transcript.append(article);
  transcript.scrollTop = transcript.scrollHeight;
  return article;
}

async function request(path, payload) {
  const options = payload === undefined
    ? {}
    : {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(payload)};
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "The local demo service did not respond.");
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
  send.disabled = value;
  for (const button of exampleButtons) button.disabled = value;
  form.setAttribute("aria-busy", String(value));
}

async function ask(text) {
  if (busy || !text.trim()) return;
  setBusy(true);
  message("YOU", text, "outgoing");
  const pending = message("ROBOT", "…");
  try {
    const result = await request("/api/ask", {text, simulate_timeout: timeoutSwitch.checked});
    const label = result.backend === "ollama" ? `LOCAL MODEL · ${result.latency_ms} ms`
      : result.backend === "fallback" ? "CHAT FALLBACK"
      : result.kind === "command" ? "ROBOT COMMAND"
      : result.kind === "clarify" ? "CLARIFICATION" : "OFFLINE REPLY";
    if (result.accepted && result.action === "gesture") wave();
    if (result.accepted && result.action === "stop") cancelWave();
    const display = result.reason ? `${result.text} (${result.reason})` : result.text;
    message(label, display, result.backend === "fallback" || result.accepted === false ? "note" : "incoming");
  } catch (error) {
    message("DEMO", error.message, "note");
  } finally {
    pending.remove();
    setBusy(false);
  }
}

function renderControls() {
  linkLoss.disabled = !currentStatus || changingLink || currentStatus.heartbeat_paused;
  reconnect.disabled = !currentStatus || changingLink ||
    !currentStatus.heartbeat_paused || currentStatus.heartbeat_ok;
}

function renderStatus(status) {
  currentStatus = status;
  const lost = Boolean(status && !status.heartbeat_ok);
  stage.classList.toggle("is-moving", Boolean(status?.moving));
  stage.classList.toggle("is-lost", lost);
  stage.classList.toggle("is-happy", status?.emotion === "happy");

  heartbeat.classList.toggle("good", Boolean(status?.heartbeat_ok));
  heartbeat.classList.toggle("warn", !status || lost);
  setText("#heartbeat", !status ? "Demo disconnected" : lost ? "Heartbeat lost" : "Heartbeat live");
  setText("#source", status?.simulator_source === "external" ? "Team simulator · Loopback" : "Built-in laptop simulator");
  setText("#chat-mode", status?.chat_mode === "ollama" ? "Local model" : "Offline replies");
  setText("#drive-value", !status ? "—" : status.moving ? "Moving" : "Stopped");
  setText("#speed-value", typeof status?.linear_mps === "number" ? `${status.linear_mps.toFixed(2)} m/s` : "—");
  setText("#action-value", typeof status?.last_action === "string" ? status.last_action.replaceAll("_", " ") : "—");
  setText("#face-label", typeof status?.emotion === "string" ? status.emotion.toUpperCase() : "—");

  let note = "Wheels are idle";
  if (!status) note = "Start the local demo to reconnect";
  else if (status.moving) note = "Simulated wheels moving";
  else if (status.last_action === "stop") note = "Stop command applied";
  else if (lost && status.heartbeat_paused) note = "Watchdog stopped simulated wheels";
  else if (status.stop_reason === "heartbeat-lost") note = "Link restored · Wheels stopped";
  else if (status.stop_reason === "command-expired") note = "Movement command expired";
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
    if (!result.accepted) throw new Error(`The drive command was rejected: ${result.reason}.`);
    message("REHEARSAL", "The simulator is driving forward. The demo has paused the heartbeat. Watch the drive state.", "note");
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
    await request("/api/reconnect", {});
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
  if (!text || busy) return;
  input.value = "";
  ask(text);
});
for (const button of exampleButtons) {
  button.addEventListener("click", () => ask(button.dataset.phrase));
}
linkLoss.addEventListener("click", showLinkLoss);
reconnect.addEventListener("click", restoreLink);
stop.addEventListener("click", async () => {
  try {
    const result = await request("/api/stop", {});
    if (!result.accepted) throw new Error(`Stop was rejected: ${result.reason}.`);
    cancelWave();
    message("ROBOT COMMAND", "Stop applied to the simulator.");
  } catch (error) {
    message("DEMO", error.message, "note");
  }
});
poll();
