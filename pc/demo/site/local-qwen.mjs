// Included only in the optional laptop build. Never include this module in the public site.
const MODEL = "qwen3:4b-instruct-2507-q4_K_M";
const ENDPOINT = "http://127.0.0.1:11434/api/chat";
const isArabic = value => /[ء-ي]/u.test(value);
const english = "You are the ECU Mobile Robot at Egyptian Chinese University. Answer in one or two short spoken English sentences, no markup. " +
  "This is a simulation. You cannot see or operate real hardware. Do not invent project details or measurements. " +
  "The laptop runs Whisper, Ollama and speech. The ESP32-WROOM handles the OLED, INMP441 mic, HC-SR04 ultrasonic distance sensor and four MG90S head and arm servos. The ESP32-CAM is separate.";
const arabic = "أنت روبوت الجامعة المصرية الصينية. جاوب بالمصري في جملة أو جملتين قصيرتين من غير تنسيق. لو مش عارف قول مش عارف. ده عرض محاكاة، مش بتشوف ولا بتحرك أي قطعة حقيقية. اللابتوب بيشغل ويسبر لفهم الكلام وكيوين عن طريق أولاما للإجابة من غير إنترنت. لوحة ESP32 بتشغل شاشة العينين والميكروفون وأربع محركات سيرفو للرأس والذراعين. بتقيس المسافة بحساس الموجات فوق الصوتية HC-SR04. الكاميرا على لوحة منفصلة.";

// These answers describe the running app. The original recordings describe the
// typed-only edition, so speak the current captions with the local voice instead.
const about = {
  answers: ["I use reviewed project answers and ask Qwen Instruct on this laptop for open questions.",
    "بستخدم إجابات الفريق عن المشروع، وللأسئلة المفتوحة بسأل كيوين على اللابتوب."],
  training: ["The team prepared project answers. Qwen Instruct is a pretrained model running locally through Ollama.",
    "الفريق جهز إجابات المشروع. كيوين نموذج متدرب قبل كده وبيشتغل على اللابتوب عن طريق أولاما."],
  voice: ["Yasmin and Kokoro recorded the tour. New replies use a local voice on the laptop.",
    "ياسمين وكوكورو سجلوا الجولة. الردود الجديدة بتتقال بصوت محلي على اللابتوب."],
  privacy: ["The simulation runs in this tab. Questions and speech are processed on this computer.",
    "المحاكاة شغالة هنا، والأسئلة والصوت بيتعالجوا على الجهاز ده."],
  recognition: ["Whisper on this laptop turns your speech into text. You can also type a question.",
    "ويسبر بيحوّل صوتك لنص على اللابتوب، وممكن تكتب سؤالك كمان."],
  mic: ["This demo uses your laptop microphone. The robot design has an INMP441 microphone next to the camera.",
    "العرض ده بيستخدم ميكروفون اللابتوب. في تصميم الروبوت الميكروفون جنب الكاميرا."],
};

export function connectQwen(request, {enabled, microphone, send}) {
  let state = enabled ? "warming" : "offline";
  let gpuLayers = 12;
  let current;
  let failure = "";
  async function chat(messages, signal) {
    const response = await send(ENDPOINT, {
      method: "POST", signal, redirect: "error", credentials: "omit",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        model: MODEL, messages, stream: false, think: false, keep_alive: "20m",
        options: {num_gpu: gpuLayers, num_thread: 4, num_ctx: 1024, num_batch: 32, use_mmap: true,
          num_predict: 110, repeat_penalty: 1.15, temperature: 0.25}
      })
    });
    const data = await response.json();
    if (!response.ok) {
      if (gpuLayers && /memory|cuda|allocat|terminated|runner/i.test(data.error || "")) {
        gpuLayers = 0;
        return chat(messages, signal);
      }
      if (response.status === 404) throw Error("Install the model with ollama pull " + MODEL);
      throw Error("Ollama could not load Qwen. Close unused apps and try again.");
    }
    if (!data.done) throw Error("Qwen did not finish its reply.");
    return data.message?.content?.trim();
  }

  function unavailable(error) {
    state = "unavailable";
    failure = error instanceof TypeError ? "Start Ollama on this laptop and ask again." :
      error.name === "TimeoutError" ? "Qwen took too long. Try again." : error.message;
  }

  // Load without sending a question. A completed turn takes priority over warmup.
  if (enabled) chat([], AbortSignal.timeout(60000)).then(() => {
    if (state === "warming") state = "ready";
  }).catch(error => { if (state === "warming") unavailable(error); });

  async function ask(payload, original) {
    const {text, history = []} = payload;
    const ar = isArabic(text);
    const start = performance.now();
    const task = current = new AbortController();
    const timer = setTimeout(() => task.abort("timeout"), 90000);
    try {
      const turns = history.slice(-2);
      const context = turns.length && isArabic(turns[0].content) === ar
        ? turns.map(({role, content}) => ({role, content: content.slice(0, 180)})) : [];
      const answer = await chat([{role: "system", content: ar ? arabic : english},
        ...context, {role: "user", content: text}], task.signal);
      if (!answer || answer.length > 800 || /(?:^|\s)(\S+(?:\s+\S+){0,3})(?:\s+\1){3}(?:\s|$)/iu.test(answer)) {
        throw Error("Qwen returned an incomplete or repetitive answer. Rephrase the question.");
      }
      state = "ready";
      return {kind: "chat", backend: "ollama", model: MODEL, text: answer, speech_id: {caption: answer},
        latency_ms: Math.round(performance.now() - start),
        trace: ["No recorded answer matched", "Answered on this laptop by " + MODEL, "No simulator command"]};
    } catch (error) {
      if (task.signal.aborted && task.signal.reason !== "timeout") return original;
      unavailable(task.signal.aborted ? new DOMException("Timed out", "TimeoutError") : error);
      return {...original, backend: "fallback", trace: [failure, "Used the recorded reply"]};
    } finally {
      clearTimeout(timer);
      if (task === current) current = null;
    }
  }

  return {
    cancel() { current?.abort(); },
    request(path, payload) {
      const result = request(path, payload);
      if (path === "/api/status") return {...result, chat_mode: "ollama", model_state: state, failure};
      if (path === "/api/voice") return {...result, hosted: false, microphone,
        voices: "Recorded replies use Yasmin and Kokoro. Open questions use local Qwen Instruct."};
      if (path === "/api/stop") current?.abort();
      if (!enabled || path !== "/api/ask" || result.kind !== "chat" || payload.simulate_timeout) return result;
      const ar = isArabic(payload.text);
      if (Object.hasOwn(about, result.topic) && (microphone || !["recognition", "mic"].includes(result.topic))) {
        const text = about[result.topic][Number(ar)];
        return {...result, text, speech_id: {caption: text}};
      }
      if (result.topic !== "unknown") return result;
      // Preserve the team's unverified-specification answer instead of guessing a number.
      if (/\b(price|cost|budget|weight|accuracy|training time|how fast|battery life)\b|سعر|تكلف|وزن|سرع[ةه]|مد[ةه] التدريب/iu.test(payload.text)) return result;
      return ask(payload, result);
    }
  };
}

// An ordinary localhost static server can use installed system voices.
// The launcher instead provides local WAV synthesis and Whisper on the same origin.
export function withLocalSpeech(Base, serverVoice) {
  return class extends Base {
    stop() {
      if (this.line) {
        this.line = null;
        window.speechSynthesis.cancel();
      }
      super.stop();
    }
    play(id, started, finished) {
      if (!id?.caption || serverVoice) return super.play(id, started, finished);
      this.stop();
      const lang = isArabic(id.caption) ? "ar" : "en";
      const synth = window.speechSynthesis;
      const voice = synth?.getVoices().find(v => v.localService && v.lang.toLowerCase().startsWith(lang));
      if (!voice) return finished("Open Start-Robot-Lab.cmd for local speech. The reply is above.");
      const line = this.line = new SpeechSynthesisUtterance(id.caption);
      line.voice = voice;
      line.lang = voice.lang;
      line.onstart = () => { if (this.line === line) started(); };
      line.onend = line.onerror = event => {
        if (this.line !== line) return;
        this.line = null;
        finished(event.type === "error" ? "Voice unavailable. The caption is above." : undefined);
      };
      synth.speak(line);
    }
  };
}
