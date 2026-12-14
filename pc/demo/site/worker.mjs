// The only dynamic request on the public site is a short clip of speech.
// No conversation history, audio storage, USB access or remote robot state.
const json = (data, status = 200) => Response.json(data, {
  status, headers: { "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" }
});

export function wav64(pcm) {
  const buffer = new Uint8Array(44 + pcm.byteLength);
  const view = new DataView(buffer.buffer);
  const write = (offset, text) => buffer.set(new TextEncoder().encode(text), offset);
  write(0, "RIFF");
  view.setUint32(4, pcm.byteLength + 36, true);
  write(8, "WAVEfmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, 16000, true);
  view.setUint32(28, 32000, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  write(36, "data");
  view.setUint32(40, pcm.byteLength, true);
  buffer.set(new Uint8Array(pcm), 44);
  let data = "";
  for (let i = 0; i < buffer.length; i += 8192) {
    data += String.fromCharCode(...buffer.subarray(i, i + 8192));
  }
  return btoa(data);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname !== "/api/transcribe") return new Response("Not found", {status: 404});
    if (request.method !== "POST" || request.headers.get("origin") !== url.origin) {
      return json({error: "Use the microphone on the robot page."}, 403);
    }
    const size = Number(request.headers.get("content-length"));
    const lang = request.headers.get("x-speech-language");
    if (request.headers.get("content-type") !== "application/octet-stream" ||
        !["ar","en","auto"].includes(lang) || !Number.isInteger(size) || size % 2 ||
        size < 2 || size > 256000) return json({error: "Invalid audio clip."}, 400);
    if (size < 6400) return json({ text: "" });
    const rate = await env.MIC_LIMIT.limit({key: request.headers.get("CF-Connecting-IP") || "anonymous"});
    if (!rate.success) return json({error: "Microphone limit reached. Try again in a minute."}, 429);
    const pcm = await request.arrayBuffer();
    if (pcm.byteLength !== size) return json({error: "Incomplete audio."}, 400);
    if (!new Int16Array(pcm).some(value => Math.abs(value) > 96)) return json({text: ""});
    try {
      const audio = wav64(pcm);
      const transcribe = language => env.AI.run("@cf/openai/whisper-large-v3-turbo", {
        audio, task: "transcribe", vad_filter: true,
        ...(language === "auto" ? {} : {language}),
        ...(language === "ar" ? {initial_prompt: "حرك يدك. ابتسم. سلم علينا. قدم المشروع. إيه وظيفة الكاميرا؟"} : {}),
      });
      let result = await transcribe(lang);
      let text = result.text?.trim() || "";
      // Short Egyptian utterances are sometimes classified as a third language.
      if (lang === "auto" && text && !/[ء-ي]/u.test(text) &&
          (/[^\x00-\x7F]/u.test(text.replace(/[’“”–—…]/gu, "")) ||
           (result.transcription_info?.language && !["en", "ar"].includes(result.transcription_info.language)))) {
        result = await transcribe("ar");
        text = result.text?.trim() || "";
      }
      if (text.length > 200) return json({error: "Please try a shorter question."}, 400);
      return json({ text });
    } catch {
      return json({error: "Cloud speech is unavailable. You can still type or use the prompts."}, 503);
    }
  }
};
