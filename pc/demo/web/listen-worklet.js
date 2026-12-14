// Audio runs at 16 kHz. Send 20 ms mono frames without playing the mic back.
class RobotInput extends AudioWorkletProcessor {
  constructor() {
    super();
    this.samples = new Int16Array(320);
    this.offset = 0;
  }
  process(inputs) {
    const channel = inputs[0]?.[0];
    if (!channel) return true;
    for (const sample of channel) {
      this.samples[this.offset++] = 32767 * Math.max(-1, Math.min(1, sample));
      if (this.offset === 320) {
        this.port.postMessage(this.samples);
        this.offset = 0;
      }
    }
    return true;
  }
}
registerProcessor("robot-input", RobotInput);
