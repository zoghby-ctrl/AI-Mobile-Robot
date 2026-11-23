import assert from 'node:assert/strict';
import test from 'node:test';
import { collectAuditPaths } from './audit.mjs';

const nul = paths => paths.length ? paths.join('\0') + '\0' : '';
function checkout(options = {}) {
  const calls = [];
  const git = args => {
    calls.push(args);
    const ok = text => ({ ok: true, text, error: '' });
    const absent = () => ({ ok: false, text: '', error: 'missing ref' });
    if (args.join(' ') === 'rev-parse --show-toplevel') return ok('/repo\n');
    if (args[0] === 'rev-parse') {
      const ref = args.at(-1);
      if (ref === 'HEAD^{commit}') return options.unborn ? absent() : ok('head\n');
      if (ref === 'origin/main^{commit}') return options.noOrigin ? absent() : ok('base\n');
      if (ref === 'main^{commit}') return options.noMain ? absent() : ok('base\n');
    }
    if (args[0] === 'merge-base') return options.unrelated ? absent() : ok('abc123\n');
    if (args[0] === 'diff') {
      assert.ok(args.includes('--no-renames'), 'Scope checks must include both rename paths');
      if (args.includes('--cached')) return ok(nul(options.staged ?? []));
      if (args.some(arg => arg.includes('...HEAD'))) {
        assert.ok(args.includes('abc123...HEAD'), 'Use the resolved common ancestor');
        return ok(nul(options.committed ?? ['protocols/audit.mjs']));
      }
      return ok(nul(options.unstaged ?? []));
    }
    if (args[0] === 'ls-files' && args.includes('--cached')) {
      // Simulate a complete main checkout with pre-existing unrelated files.
      const tracked = ['.env.example', 'README.md', 'simulator/server.mjs',
        'protocols/audit.mjs', ...(options.tracked ?? [])];
      assert.deepEqual(args.slice(-2), ['--', 'protocols/'], 'Content enumeration must be protocol-only');
      return ok(nul(tracked.filter(path => path.startsWith('protocols/'))));
    }
    if (args[0] === 'ls-files') return ok(nul(options.untracked ?? []));
    throw new Error(`Unexpected or mutating Git command: ${args.join(' ')}`);
  };
  return { git, calls };
}

test('full checkout ignores pre-existing unrelated main files for scope and content', () => {
  const { git, calls } = checkout({ staged: ['protocols/package-lock.json'],
    unstaged: ['protocols/README.md'], untracked: ['protocols/audit.test.mjs'] });
  const result = collectAuditPaths(git);
  assert.equal(result.base, 'origin/main');
  assert.equal(result.mergeBase, 'abc123');
  assert.deepEqual(result.changed, ['protocols/audit.mjs', 'protocols/package-lock.json',
    'protocols/README.md', 'protocols/audit.test.mjs']);
  assert.ok(result.files.every(path => path.startsWith('protocols/')));
  assert.ok(calls.every(args => ['rev-parse', 'merge-base', 'diff', 'ls-files'].includes(args[0])));
});

for (const phase of ['committed', 'staged', 'unstaged', 'untracked']) {
  test(`rejects an out-of-scope ${phase} path`, () => {
    assert.throws(() => collectAuditPaths(checkout({ [phase]: ['.env.example'] }).git), /Out-of-scope file: .env.example/);
  });
}
test('rejects the old outside path of a rename into protocols', () => {
  assert.throws(() => collectAuditPaths(checkout({
    committed: ['controller/old.mjs', 'protocols/new.mjs'],
  }).git), /Out-of-scope file: controller\/old.mjs/);
});
test('checks staged changes even when the working tree undoes them', () => {
  assert.throws(() => collectAuditPaths(checkout({ staged: ['controller/server.mjs'],
    unstaged: ['controller/server.mjs'] }).git), /Out-of-scope file/);
});
test('deleted protocol paths still receive scope validation', () => {
  const result = collectAuditPaths(checkout({ committed: ['protocols/deleted.mjs'] }).git);
  assert.ok(result.changed.includes('protocols/deleted.mjs'));
});
test('rejects committed node_modules paths', () => {
  assert.throws(() => collectAuditPaths(checkout({
    committed: ['protocols/node_modules/ajv/package.json'],
  }).git), /Dependency directory in changes/);
});
test('rejects pre-existing tracked node_modules even with no PR changes there', () => {
  assert.throws(() => collectAuditPaths(checkout({
    tracked: ['protocols/node_modules/ajv/package.json'],
  }).git), /Dependency directory is tracked or unignored/);
});
test('uses local main when origin/main is unavailable', () => {
  assert.equal(collectAuditPaths(checkout({ noOrigin: true }).git).base, 'main');
});
test('fails explicitly if an existing checkout has no base ref', () => {
  assert.throws(() => collectAuditPaths(checkout({ noOrigin: true, noMain: true }).git), /Cannot resolve a common base/);
});
test('fails explicitly when refs have no common ancestor', () => {
  assert.throws(() => collectAuditPaths(checkout({ unrelated: true }).git), /Cannot resolve a common base/);
});
test('unborn repository checks local paths without claiming a main comparison', () => {
  const { git, calls } = checkout({ unborn: true, untracked: ['protocols/audit.mjs'] });
  const result = collectAuditPaths(git);
  assert.equal(result.unborn, true);
  assert.equal(result.base, null);
  assert.deepEqual(result.changed, ['protocols/audit.mjs']);
  assert.ok(!calls.some(args => args[0] === 'merge-base'));
});
