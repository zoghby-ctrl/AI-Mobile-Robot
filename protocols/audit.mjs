import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const splitPaths = text => text.split('\0').filter(Boolean);

function runGit(args) {
  const result = spawnSync('git', args, {
    cwd: root, encoding: 'utf8', env: { ...process.env, GIT_OPTIONAL_LOCKS: '0' },
    maxBuffer: 16 * 1024 * 1024,
  });
  if (result.error) throw result.error;
  return { ok: result.status === 0, text: result.stdout, error: result.stderr };
}

// Only read-only Git commands are used. Injection supports regression checks
// without creating repositories, commits, branches, or index changes.
export function collectAuditPaths(git = runGit) {
  const read = args => {
    const result = git(args);
    assert.ok(result.ok, `git ${args.join(' ')} failed: ${result.error ?? ''}`);
    return result.text;
  };
  read(['rev-parse', '--show-toplevel']);
  const hasHead = git(['rev-parse', '--verify', '--quiet', 'HEAD^{commit}']).ok;
  let base = null;
  let mergeBase = null;
  if (hasHead) {
    for (const candidate of ['origin/main', 'main']) {
      if (!git(['rev-parse', '--verify', '--quiet', `${candidate}^{commit}`]).ok) continue;
      const result = git(['merge-base', candidate, 'HEAD']);
      if (result.ok && result.text.trim()) {
        base = candidate;
        mergeBase = result.text.trim();
        break;
      }
    }
    assert.ok(base, 'Cannot resolve a common base with origin/main or main; provide a local base ref before running the PR audit.');
  }
  const changed = new Set();
  const add = args => { for (const path of splitPaths(read(args))) changed.add(path); };
  if (hasHead) {
    // Disable rename detection so both paths of a rename are scope checked.
    add(['diff', '--name-only', '-z', '--no-renames', `${mergeBase}...HEAD`, '--']);
  }
  // Check index and working tree separately, even if one undoes the other.
  add(['diff', '--cached', '--name-only', '-z', '--no-renames', '--']);
  add(['diff', '--name-only', '-z', '--no-renames', '--']);
  add(['ls-files', '-z', '--others', '--exclude-standard']);
  for (const path of changed) {
    assert.ok(path.startsWith('protocols/'), `Out-of-scope file: ${path}`);
    assert.ok(!path.split('/').includes('node_modules'), `Dependency directory in changes: ${path}`);
  }
  const files = [...new Set(splitPaths(read([
    'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', 'protocols/',
  ])))];
  for (const path of files) {
    assert.ok(!path.split('/').includes('node_modules'), `Dependency directory is tracked or unignored: ${path}`);
  }
  return { base, mergeBase, changed: [...changed], files, unborn: !hasHead };
}

export function runAudit() {
  const { base, mergeBase, changed, files, unborn } = collectAuditPaths();
  if (unborn) {
    console.log('NOTE: No HEAD commit or base exists; checking local changes only. PR comparison against main is NOT verified.');
  } else {
    console.log(`PASS: PR scope against ${base} (merge-base ${mergeBase}).`);
  }
  console.log(`PASS: ${changed.length} changed/untracked paths are inside protocols/; no node_modules paths are included.`);
  const required = ['.gitignore', 'package.json', 'package-lock.json', 'robot-messages.schema.json',
    'README.md', 'contract.mjs', 'verify.mjs', 'audit.mjs', 'fixtures/scenarios.json'];
  for (const name of required) {
    assert.ok(files.includes(`protocols/${name}`), `Required protocol file is missing or ignored: protocols/${name}`);
    assert.ok(existsSync(new URL(name, import.meta.url)), `Required protocol file was deleted: ${name}`);
  }
  let audited = 0;
  for (const path of files) {
    // Deleted paths still receive scope checks above, but have no content to scan.
    if (!existsSync(new URL('../' + path, import.meta.url))) continue;
    assert.ok(!/\.(?:pem|key|p12|pfx|pt|pth|onnx|safetensors|bin|wav|mp3|mp4|mov)$/i.test(path), `Sensitive asset type: ${path}`);
    assert.ok(!/(?:^|\/)\.env(?:\.|$)/.test(path), `Environment file: ${path}`);
    const content = readFileSync(new URL('../' + path, import.meta.url), 'utf8');
    assert.ok(!/[\t ]+\r?$/m.test(content), `Trailing whitespace: ${path}`);
    const secret = /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}|\bsk-[A-Za-z0-9_-]{30,}/;
    assert.ok(!secret.test(content), `Possible credential in ${path}`);
    audited++;
  }
  const manifest = JSON.parse(readFileSync(new URL('package.json', import.meta.url), 'utf8'));
  const lock = JSON.parse(readFileSync(new URL('package-lock.json', import.meta.url), 'utf8'));
  assert.equal(lock.lockfileVersion, 3, 'Expected npm lockfile version 3');
  for (const key of ['dependencies', 'devDependencies']) {
    assert.deepEqual(lock.packages[''][key] ?? {}, manifest[key] ?? {}, `Lockfile ${key} differs from package.json`);
  }
  assert.equal(lock.packages['node_modules/ajv'].version, manifest.devDependencies.ajv, 'Locked Ajv version differs from the exact manifest version');
  console.log(`PASS: ${audited} protocol files audited; no trailing whitespace, credential-pattern matches or sensitive asset types.`);
  console.log('PASS: package-lock.json is reviewable and matches package.json, including the exact Ajv version.');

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
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) runAudit();
