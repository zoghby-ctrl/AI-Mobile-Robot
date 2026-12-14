// Use same-origin audio for either the local app or the public site.
const RATE = 16000;
const SECONDS = 5;

async function pcm16(blob) {
  // Let the browser decode its native recorder format. Send bounded mono samples,
  // never a file for the server to open or an arbitrary media container.
  const decoder = new OfflineAudioContext(1, 1, RATE);
  const buffer = await decoder.decodeAudioData(await blob.arrayBuffer());
  const samples = buffer.getChannelData(0);
  const pcm = new DataView(new ArrayBuffer(Math.min(samples.length, RATE * SECONDS) * 2));
  for (let i = 0; i < pcm.byteLength / 2; i++) {
    pcm.setInt16(i * 2, Math.max(-1, Math.min(1, samples[i])) * 32767, true);
  }
  return pcm.buffer;
}

export class LocalAudio {
  unlock() {
    this.context ??= new AudioContext();
    if (this.context.state === "suspended") this.context.resume().catch(() => {});
  }

  stop() {
    this.playing?.abort();
    this.playing = null;
    this.source?.stop();
    this.source = null;
  }

  async play(id, onStart, onFinish) {
    this.stop();
    const task = new AbortController();
    this.playing = task;
    const timer = setTimeout(() => task.abort("timeout"), 30000);
    try {
      const response = /^\/speech\/(ar|en)-[a-z_]+\.wav$/.test(id)
        ? await fetch(id, {signal: task.signal})
        : await fetch("/api/speech", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id }), signal: task.signal,
      });
      if (!response.ok) throw new Error("Audio unavailable");
      const buffer = await this.context.decodeAudioData(await response.arrayBuffer());
      if (this.playing !== task) return;
      if (this.context.state !== "running" || task.signal.aborted) throw new Error("Audio blocked");
      const source = this.context.createBufferSource();
      this.source = source;
      source.buffer = buffer;
      source.connect(this.context.destination);
      source.onended = () => {
        source.disconnect();
        if (this.playing !== task) return;
        this.source = this.playing = null;
        onFinish();
      };
      source.start();
      onStart();
    } catch {
      if (this.playing !== task) return;
      this.playing = null;
      onFinish("Audio unavailable. Try replaying the reply.");
    } finally {
      clearTimeout(timer);
    }
  }

  cancelInput() {
    this.capture?.abort();
    this.capture = null;
    this.finishInput?.();
  }

  async listen(language, group, onState, onDone) {
    const task = new AbortController();
    this.capture = task;
    let stream, timer, deadline;
    const release = () => {
      clearTimeout(timer);
      stream?.getTracks().forEach(track => track.stop());
    };
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
      });
      if (task.signal.aborted) return;
      const recorder = new MediaRecorder(stream);
      const parts = [];
      const recorded = new Promise((resolve, reject) => {
        recorder.ondataavailable = event => parts.push(event.data);
        recorder.onstop = () => resolve(new Blob(parts, { type: recorder.mimeType }));
        recorder.onerror = event => reject(event.error);
        recorder.start();
      });
      this.finishInput = () => {
        if (recorder.state === "recording") recorder.stop();
        release();
      };
      timer = setTimeout(this.finishInput, SECONDS * 1000);
      onState("recording");
      const blob = await recorded;
      release();
      if (task.signal.aborted) return;
      this.finishInput = null;
      onState("transcribing");
      deadline = setTimeout(() => task.abort("timeout"), 45000);
      const response = await fetch("/api/transcribe", {
        method: "POST",
        headers: { "Content-Type": "application/octet-stream", "X-Speech-Language": language, "X-Prompt-Group": group },
        body: await pcm16(blob), signal: task.signal,
      });
      const data = await response.json();
      if (this.capture === task) {
        onDone(data.text || "", data.error || "No speech detected. Try again or type.");
      }
    } catch (error) {
      if (this.capture !== task) return;
      const note = error.name === "NotAllowedError"
        ? "Microphone access denied. Allow it in the browser or type."
        : "Couldn’t transcribe the audio. Try again or type.";
      onDone("", note);
    } finally {
      release();
      clearTimeout(deadline);
      if (this.capture === task) this.finishInput = this.capture = null;
    }
  }
}
