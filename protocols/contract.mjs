// Executable review oracle for the fixtures; no server or hardware driver.
// Clocks are injected so downstream modules can replay identical cases.
export const startup = () => ({
  simulated: true, heartbeat_ok: false, moving: false,
  linear_mps: 0.0, angular_rps: 0.0, last_action: null,
  last_seq: null, emotion: 'idle',
});

export function createContract(validate) {
  const status = startup();
  let heartbeatAt = null;
  let motionUntil = null;
  let previousMono = -Infinity;
  const halt = () => {
    status.moving = false;
    status.linear_mps = 0;
    status.angular_rps = 0;
    motionUntil = null;
  };
  return ({ method, path, body, raw_body, unix_ms, monotonic_ms }) => {
    if (monotonic_ms < previousMono) throw new Error('Monotonic clock went backward');
    previousMono = monotonic_ms;
    status.heartbeat_ok = heartbeatAt !== null && monotonic_ms - heartbeatAt < 1000;
    if (!status.heartbeat_ok || (motionUntil !== null && monotonic_ms >= motionUntil)) halt();
    const reply = (http, reason = null) => ({
      http, body: { accepted: reason === null, reason }, status: { ...status },
    });
    if (method === 'GET' && path === '/status') {
      return { http: 200, body: { ...status }, status: { ...status } };
    }
    if (raw_body !== undefined) {
      try { body = JSON.parse(raw_body); }
      catch { return reply(400, 'invalid_json'); }
    }
    if (method === 'POST' && path === '/heartbeat') {
      if (body === null || Array.isArray(body) || typeof body !== 'object' || Object.keys(body).length) {
        return reply(400, 'invalid_heartbeat');
      }
      heartbeatAt = monotonic_ms;
      status.heartbeat_ok = true;
      return reply(200);
    }
    if (method !== 'POST' || path !== '/command') throw new Error('Unknown fixture endpoint');
    if (!validate(body)) return reply(400, 'invalid_command');
    if (body.action === 'stop') {
      halt();
      status.last_action = 'stop';
      return reply(200);
    }
    if (['look', 'speak'].includes(body.action)) {
      return reply(409, 'unsupported_action');
    }
    if (status.last_seq !== null && body.seq <= status.last_seq) return reply(409, 'duplicate_seq');
    const motion = ['move', 'turn'].includes(body.action);
    if (motion) {
      if (body.timestamp_ms > unix_ms) return reply(409, 'future_command');
      const remaining = body.expires_ms - (unix_ms - body.timestamp_ms);
      if (remaining <= 0) return reply(409, 'expired_command');
      if (!status.heartbeat_ok) return reply(409, 'heartbeat_timeout');
      motionUntil = monotonic_ms + remaining;
      status.linear_mps = body.action === 'move' ? body.linear_mps : 0;
      status.angular_rps = body.action === 'turn' ? body.angular_rps : 0;
      status.moving = status.linear_mps !== 0 || status.angular_rps !== 0;
    }
    if (body.action === 'set_emotion') status.emotion = body.emotion;
    status.last_action = body.action;
    status.last_seq = body.seq;
    return reply(200);
  };
}
