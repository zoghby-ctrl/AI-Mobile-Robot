import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const files = [...new Set(execFileSync('git', ['ls-files', '-z', '--cached', '--others', '--exclude-standard'],
  { cwd: root, encoding: 'utf8' }).split('\0').filter(Boolean))];
assert.ok(files.length > 0, 'No reviewable files');
for (const path of files) {
  assert.ok(path.startsWith('protocols/'), `Out-of-scope file: ${path}`);
  assert.ok(!/\.(?:pem|key|p12|pfx|pt|pth|onnx|safetensors|bin|wav|mp3|mp4|mov)$/i.test(path), `Sensitive asset type: ${path}`);
  assert.ok(!/(?:^|\/)\.env(?:\.|$)/.test(path), `Environment file: ${path}`);
  const content = readFileSync(new URL('../' + path, import.meta.url), 'utf8');
  assert.ok(!/[\t ]+\r?$/m.test(content), `Trailing whitespace: ${path}`);
  const secret = /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}|\bsk-[A-Za-z0-9_-]{30,}/;
  assert.ok(!secret.test(content), `Possible credential in ${path}`);
}
console.log(`PASS: ${files.length} reviewable files, all inside protocols/; no trailing whitespace, credential-pattern matches or sensitive asset types.`);

const draftFlag = process.argv.indexOf('--draft');
if (draftFlag !== -1) {
  assert.ok(process.argv[draftFlag + 1], 'Supply draft schema path after --draft');
  const draft = JSON.parse(readFileSync(process.argv[draftFlag + 1], 'utf8'));
  const schema = JSON.parse(readFileSync(new URL('robot-messages.schema.json', import.meta.url), 'utf8'));
  assert.deepEqual(Object.keys(schema.properties), Object.keys(draft.properties));
  for (const [name, original] of Object.entries(draft.properties)) {
    const { description, ...actual } = schema.properties[name];
    const expected = name === 'gesture' ? { ...original, enum: ['wave', 'greeting', 'none'] } : original;
    assert.deepEqual(actual, expected, `Draft constraint changed: ${name}`);
  }
  assert.deepEqual(schema.required, draft.required);
  assert.equal(schema.additionalProperties, draft.additionalProperties);
  assert.equal(schema.$schema, draft.$schema);
  console.log(`PASS: all ${Object.keys(draft.properties).length} draft properties audited; action names and numeric limits unchanged. Gesture enum restricted to wave/greeting/none as requested.`);
}
