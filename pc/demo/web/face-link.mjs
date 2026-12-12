// RobotController consumes one uppercase ASCII byte, without a line ending.
// Never forward user text, simulator commands, or model output over serial.
const byte = (mode) => Uint8Array.of(mode.charCodeAt(0));

export class FaceLink {
  constructor(serial, onState, bootDelay = 2000) {
    this.serial = serial;
    this.onState = onState;
    this.bootDelay = bootDelay;
    this.mode = "I";
    this.link = null;
  }

  update({ listening, thinking, speaking }) {
    const mode = listening ? "L" : thinking ? "T" : speaking ? "S" : "I";
    if (this.mode === mode) return;
    this.mode = mode;
    if (this.link?.ready) this.writeMode(this.link);
  }

  writeMode(link) {
    const mode = this.mode;
    link.queue = link.queue
      .then(() => {
        if (link === this.link) return link.writer.write(byte(mode));
      })
      .catch(() => {
        if (link === this.link) void this.disconnect("lost");
      });
  }

  async connect() {
    if (this.link) return;
    const link = { queue: Promise.resolve() };
    this.link = link;
    this.onState("choosing");
    try {
      const port = await this.serial.requestPort();
      if (link !== this.link) return;
      await port.open({ baudRate: 115200 });
      if (link !== this.link) {
        await port.close();
        return;
      }
      link.port = port;
      link.writer = port.writable.getWriter();
      link.onLoss = () => this.disconnect("lost");
      port.addEventListener("disconnect", link.onLoss, { once: true });
      this.onState("starting");
      // Opening a USB adapter can reset the DevKit. Sync only the latest mode.
      link.timer = setTimeout(() => {
        link.ready = true;
        this.writeMode(link);
        this.onState("connected");
      }, this.bootDelay);
    } catch (error) {
      if (link === this.link)
        await this.disconnect(error.name === "NotFoundError" ? "idle" : "failed");
    }
  }

  async disconnect(state = "idle") {
    const link = this.link;
    if (!link) return;
    this.link = null;
    clearTimeout(link.timer);
    this.onState("closing");
    if (link.onLoss) link.port.removeEventListener("disconnect", link.onLoss);
    try {
      await link.queue;
      if (link.ready && state === "idle") await link.writer.write(byte("I"));
    } catch {
      state = "lost";
    } finally {
      link.writer?.releaseLock();
      try {
        await link.port?.close();
      } catch {
        state = "lost";
      }
      if (!this.link) this.onState(state);
    }
  }
}
