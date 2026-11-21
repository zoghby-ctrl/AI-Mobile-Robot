import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import Ajv2020 from 'ajv/dist/2020.js';
import { createContract, startup } from './contract.mjs';

const read = name => JSON.parse(readFileSync(new URL(name, import.meta.url), 'utf8'));
const schema = read('robot-messages.schema.json');
const ajv = new Ajv2020({ allErrors: true, strict: true });
const validate = ajv.compile(schema);
let steps = 0;
const coverage = new Set();
for (const scenario of read('fixtures/scenarios.json').scenarios) {
  const run = createContract(validate);
  let previousStatus = startup();
  for (const step of scenario.steps) {
    const label = `${scenario.name}: ${step.name}`;
    if (step.schema_valid !== undefined) {
      assert.equal(validate(step.request.body), step.schema_valid, `${label}: schema`);
    }
    const actual = run(step.request);
    const { accepted, reason, state_changes, ...wire } = step.expected;
    assert.deepEqual(actual, wire, label);
    assert.ok([200, 400, 409].includes(actual.http), `${label}: HTTP status`);
    assert.equal(accepted, actual.http === 200, `${label}: explicit acceptance`);
    assert.equal(reason, actual.body.reason ?? null, `${label}: explicit reason`);
    const changes = Object.fromEntries(Object.entries(actual.status)
      .filter(([key, value]) => value !== previousStatus[key])
      .map(([key, value]) => [key, { from: previousStatus[key], to: value }]));
    assert.deepEqual(state_changes, changes, `${label}: explicit state changes`);
    previousStatus = actual.status;
    for (const item of step.cases ?? []) coverage.add(item);
    steps++;
  }
}
for (const item of ['heartbeat', 'valid_stop', 'valid_wave', 'valid_move',
  'stale_command', 'duplicate_command', 'unknown_action', 'missing_argument', 'out_of_range_speed']) {
  assert.ok(coverage.has(item), `Missing required fixture case: ${item}`);
}

// Independently assert required arguments, forbidden cross-action fields, and
// the original draft limits, including reserved action shapes.
const envelope = { version: 1, seq: 0, timestamp_ms: 0, expires_ms: 1 };
const args = { stop: {}, move: { linear_mps: 0.25 }, turn: { angular_rps: -0.8 },
  look: { pan_deg: 60, tilt_deg: -30 }, gesture: { gesture: 'wave' },
  speak: { text: 'hello' }, set_emotion: { emotion: 'idle' } };
let checks = 0;
function check(command, expected) {
  assert.equal(validate(command), expected, JSON.stringify(command));
  checks++;
}
for (const [action, fields] of Object.entries(args)) {
  const command = { ...envelope, action, ...fields };
  check(command, true);
  for (const field of Object.keys(fields)) {
    const missing = { ...command };
    delete missing[field];
    check(missing, false);
  }
  for (const [field, value] of Object.entries({ linear_mps: 0, angular_rps: 0,
    pan_deg: 0, tilt_deg: 0, gesture: 'none', emotion: 'idle', text: '' })) {
    if (!(field in fields)) check({ ...command, [field]: value }, false);
  }
  check({ ...command, confidence: 0 }, true);
  check({ ...command, confidence: 1 }, true);
  check({ ...command, confidence: 1.01 }, false);
  check({ ...command, extra: 1 }, false);
}
for (const [action, field, low, high] of [
  ['move', 'linear_mps', -0.25, 0.25], ['turn', 'angular_rps', -0.8, 0.8],
  ['look', 'pan_deg', -60, 60], ['look', 'tilt_deg', -30, 30],
  ['stop', 'expires_ms', 1, 2000], ['stop', 'confidence', 0, 1],
]) {
  for (const value of [low, high]) check({ ...envelope, action, ...args[action], [field]: value }, true);
  for (const value of [low - 0.01, high + 0.01, '0', null]) {
    check({ ...envelope, action, ...args[action], [field]: value }, false);
  }
}
for (const field of ['version', 'seq', 'timestamp_ms', 'expires_ms', 'action']) {
  const command = { ...envelope, action: 'stop' };
  delete command[field];
  check(command, false);
}
for (const field of ['seq', 'timestamp_ms']) {
  for (const value of [-1, 0.5, '1', null]) check({ ...envelope, action: 'stop', [field]: value }, false);
}
check({ ...envelope, action: 'stop', version: 2 }, false);
check({ ...envelope, action: 'stop', expires_ms: 1.5 }, false);
check({ ...envelope, action: 'gesture', gesture: 'point' }, false);
for (const gesture of ['wave', 'greeting', 'none']) check({ ...envelope, action: 'gesture', gesture }, true);
check({ ...envelope, action: 'gesture', gesture: 'unknown' }, false);
for (const emotion of schema.properties.emotion.enum) check({ ...envelope, action: 'set_emotion', emotion }, true);
check({ ...envelope, action: 'set_emotion', emotion: 'unknown' }, false);
check({ ...envelope, action: 'speak', text: 'x'.repeat(240) }, true);
check({ ...envelope, action: 'speak', text: 'x'.repeat(241) }, false);
console.log(`PASS: ${steps} fixture steps; ${checks} independent schema checks (Draft 2020-12).`);
