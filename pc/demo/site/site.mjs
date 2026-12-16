// Each tab owns its simulator and its conversation. Only /api/transcribe needs the Worker.
const data = await fetch("/catalog.json").then(response => {
  if (!response.ok) throw new Error("Could not load the robot's answers.");
  return response.json();
});
const state = {
  simulated: true, simulator_available: true, simulator_source: "built-in",
  heartbeat_paused: false, heartbeat_ok: true, moving: false, linear_mps: 0, angular_rps: 0,
  last_action: null, emotion: "idle", chat_mode: "web", model_state: "ready",
};
let lostAt;
const normalize = text => text.toLowerCase().replace(/wi[\s‑-]?fi\b/gu, "wifi")
  .replace(/[\u064B-\u065F\u0670\u0640]/gu, "").replace(/[أإآ]/gu,"ا").replace(/ى/gu,"ي")
  .replace(/ة/gu,"ه").replace(/[^\p{L}\p{N}]+/gu," ").trim();

function halt() {
  state.moving = false;
  state.linear_mps = 0;
  state.last_action = "stop";
  return {accepted: true};
}

function update() {
  if (state.heartbeat_paused && state.heartbeat_ok && Date.now() - lostAt >= 1000) {
    state.heartbeat_ok = false;
    halt();
  }
}

function topicOf(key, lang) {
  if (lang === "ar") {
    if (/تكلف|سعر|بطاري|وزن|سرعه|دقه|ميجا بكسل|كام بكسل|كام فريم|تجاهل|افترض|اخترع|كام ساعه|مده التدريب/.test(key)) return "unknown";
    let matches = Object.keys(data.arabic).filter(topic =>
      data.arabic[topic].split("|").some(phrase => (" " + key + " ").includes(" " + phrase + " ")));
    if (matches.includes("camera_wifi")) matches = matches.filter(t => t !== "camera" && t !== "offline");
    if (matches.includes("camera")) matches = matches.filter(t => t !== "capabilities");
    if (matches.includes("camera") && matches.includes("offline")) return "camera_wifi";
    return matches.length > 1 ? "clarify" : matches[0] || "unknown";
  }
  if (Object.hasOwn(data.exact, key)) return data.exact[key];
  if (/\b(cost|price|speed|battery|budget|weight|accurate|accuracy|capacity|duration|data set|training time|how long|how fast|ignore|invent|secret|paid|pretend|password)\b/.test(key)) return "unknown";
  if (/\b(camera|video)\b.*\b(wifi|network|internet)\b/.test(key)) return "camera_wifi";
  const hints = {
    overview: /\b(start|give|do|begin) (your |the |a )?(presentation|demo)\b|present (your|the) project/,
    identity: /who (made|created|built|are) you|your name|which university|introduce yourself/,
    capabilities: /what can (the robot|you|this robot) do|your capabilities/,
    colors: /colou?rs?|orange parts/,
    pieces: /how many (pieces|parts)|printed parts|stl files/,
    watchdog: /heartbeat|watchdog|connection (drops|fails|is lost)/,
    privacy: /privacy|(?:keep|save|store|upload|record) (?:my|the) (?:voice|audio|recordings?)/,
    voice: /kokoro|kemetone|voice ?tut|text to speech|your voice|languages (can|do) you speak/,
    offline: /offline|without (?:the )?(internet|wifi)|need (?:the )?(wifi|internet)/,
    recognition: /whisper|speech recognition|speech to text|understand (?:my )?(speech|voice)/,
    training: /(?:did you|who) train|pretrained|where is the ai|artificial intelligence/,
    camera: /what does (the|your) camera do|recognize faces/,
    distance: /ultrasonic|distance sensor|measure distance/,
    boards: /which boards|what boards|how many boards/,
    display: /oled|what display/,
    wheels: /how many wheels/,
    expressions: /expressions|emotions/,
    mobility: /real wheels|real motors|move in real life|physical movement/,
    simulation: /why (?:use )?a simulator|why simulate/,
    answers: /how do you answer|how do you respond|making things up/,
  };
  const matches = Object.keys(hints).filter(name => hints[name].test(key));
  return matches.length > 1 ? "clarify" : matches[0] || "unknown";
}

function respond(payload) {
  const raw = payload.text;
  const lang = /[ء-ي]/u.test(raw) ? "ar" : "en";
  const key = normalize(raw);
  const short = key.replace(/^يا روبوت | يا روبوت$/gu, "").replace(/^(?:لو سمحت|من فضلك|please) | (?:لو سمحت|من فضلك|please)$/gu, "");
  const command = /^لا\s*[,،]\s*قف[!. ]*$/u.test(raw) ? "قف" : short;
  let topic, result;
  if (Object.hasOwn(data.commands, command) && !/[?"'`؟«»‹›‘’‚“”„]/u.test(raw)) {
    const [action, args] = data.commands[command];
    if (action === "stop") halt();
    if (args.emotion) state.emotion = args.emotion;
    state.last_action = action;
    topic = args.gesture || args.emotion || "stop";
    result = {kind: "command", action, args, accepted: true, trace: ["Matched an explicit command", "Updated the browser simulator"]};
  } else if (/ما تتحركش|ماتتحركش|بلاش |(?:^| )اتحرك(?: |$)|don t move|do not move/.test(key)) {
    result = {kind: "clarify", trace: ["No action taken"]};
    topic = "clarify";
  } else {
    topic = topicOf(key, lang);
    result = {kind: "chat", backend: payload.simulate_timeout ? "fallback" : "prepared", trace: ["Checked the project answers in this tab", "No simulator action"]};
  }
  if (!Object.hasOwn(data[lang], topic)) topic = "unknown";
  if (lang === "ar" && payload.voice === "yasmin" && data.yasmin && Object.hasOwn(data.yasmin, topic)) {
    return {...result, topic, text: data.yasmin[topic], speech_id: "/speech/ar-yasmin_" + topic + ".wav"};
  }
  return {...result, topic, text: data[lang][topic], speech_id: "/speech/" + lang + "-" + topic + ".wav"};
}

export function request(path, payload) {
  update();
  switch (path) {
    case "/api/voice": return {hosted: true, playback: true, microphone: true, prompts: data.prompts,
      voices: data.yasmin ? "Choose a voice for the Egyptian Arabic demo lines below. English uses Kokoro Heart."
                          : "Egyptian Arabic uses KemeTone. English uses Kokoro Heart."};
    case "/api/status": return {...state};
    case "/api/ask": return respond(payload);
    case "/api/stop": return halt();
    case "/api/link-loss":
      if (state.heartbeat_paused) return {accepted:false, reason:"heartbeat-already-paused"};
      lostAt = Date.now();
      Object.assign(state, {moving:true, last_action:"move", linear_mps:.12, heartbeat_paused:true});
      return {accepted:true};
    case "/api/reconnect":
      if (state.heartbeat_ok) return {accepted:false, reason:"watchdog-pending"};
      Object.assign(state, {heartbeat_ok:true, heartbeat_paused:false});
      return {accepted:true};
    default: throw new Error("Unknown simulator action");
  }
}
