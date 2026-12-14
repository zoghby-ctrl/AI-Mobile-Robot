// Keep one permission grant. Gate capture while transcribing and during playback.
export class Conversation {
  constructor(onTurn, onStatus, onEnd, onLevel = () => {}) {
    this.level = onLevel;
    this.onTurn = onTurn;
    this.status = onStatus;
    this.onEnd = onEnd;
    this.abort = new AbortController();
    this.floor = 0.002;
  }

  async start() {
    try {
      this.status("Allow the microphone to start talking…");
      this.context = new AudioContext({ sampleRate: 16000 });
      await this.context.resume();
      await this.context.audioWorklet.addModule("/listen-worklet.js");
      if (this.abort.signal.aborted) return;
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 }
      });
      if (this.abort.signal.aborted) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      this.track = stream.getAudioTracks()[0];
      this.track.onended = () => this.stop("Microphone disconnected.");
      this.node = new AudioWorkletNode(this.context, "robot-input");
      this.context.createMediaStreamSource(stream).connect(this.node).connect(this.context.destination);
      this.node.port.onmessage = event => this.frame(event.data);
      this.resume();
    } catch (error) {
      this.stop(error.name === "NotAllowedError" ? "Microphone blocked. Allow access in your browser." :
        "Microphone unavailable. Try opening this page in Chrome or Edge.");
    }
  }

  resume() {
    if (this.abort.signal.aborted) return;
    this.track.enabled = true;
    this.frames = [];
    this.silence = this.voiced = 0;
    this.ready = true;
    this.status("Listening · اتكلم بالمصري أو بالإنجليزي");
    this.timer = setTimeout(() => this.stop("Paused after 60 seconds of silence."), 60000);
  }

  frame(samples) {
    if (!this.ready) return;
    let power = 0;
    for (const value of samples) power += value * value;
    const rms = Math.sqrt(power / samples.length) / 32768;
    this.level(Math.min(1, rms * 11));
    const speech = rms > Math.max(0.008, this.floor * 3);
    if (!speech && !this.voiced) this.floor += (rms - this.floor) * .04;
    this.frames.push(samples);
    if (speech) {
      this.voiced++;
      this.silence = 0;
      if (this.voiced === 6) this.status("Hearing you… · سامعك");
    } else if (++this.silence >= 8 && this.voiced < 6) {
      this.voiced = 0;
      if (this.frames.length > 16) this.frames.shift();
    }
    if (!this.voiced && this.frames.length > 16) this.frames.splice(0, this.frames.length - 16);
    if (this.frames.length >= 400 || (this.voiced >= 6 && this.silence >= 36)) {
      if (this.voiced < 6) { this.frames = []; return; }
      this.ready = false;
      this.track.enabled = false;
      clearTimeout(this.timer);
      const pcm = new Int16Array(this.frames.length * 320);
      this.frames.forEach((frame, i) => pcm.set(frame, i * 320));
      this.frames = [];
      this.submit(pcm);
    }
  }

  prompt(phrase) {
    if (!this.ready) return;
    this.ready = false;
    this.track.enabled = false;
    this.frames = [];
    clearTimeout(this.timer);
    this.submit(phrase);
  }

  async submit(pcm) {
    const signal = this.abort.signal;
    try {
      this.level(0);
      this.status(typeof pcm === "string" ? "Preparing a reply…" : "Transcribing…");
      this.timer = setTimeout(() => this.stop("Speech timed out. Try again."), 45000);
      const text = await this.onTurn(pcm, signal, () => clearTimeout(this.timer));
      if (signal.aborted) return;
      if (!text) this.status("I missed that. Try again…");
      this.timer = setTimeout(() => this.resume(), text ? 380 : 850);
    } catch (error) {
      this.stop(error.message || "Speech unavailable. Try again.");
    }
  }

  stop(note = "") {
    if (this.abort.signal.aborted) return;
    this.abort.abort();
    clearTimeout(this.timer);
    this.ready = false;
    this.track?.stop();
    this.node?.disconnect();
    this.context?.close().catch(() => {});
    this.onEnd(note);
  }
}
