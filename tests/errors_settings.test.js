'use strict';
const test = require('node:test');
const assert = require('node:assert');
const { RuleBlocked, RuleError } = require('../rules/errors');
const { DEFAULTS, validate } = require('../rules/settings');
const { IngestError, need } = require('../ingest/common');

test('RuleBlocked / RuleError carry their ids', () => {
  const b = new RuleBlocked('Q1', 'keeper cost');
  assert.equal(b.question, 'Q1');
  assert.match(b.message, /Q1: keeper cost/);
  assert.equal(new RuleBlocked('Q2').message, 'Rule blocked on Q2');
  const e = new RuleError('R-X-1', 'bad');
  assert.equal(e.ruleId, 'R-X-1');
});

// covers R-SET-1
test('validate: defaults, overrides, and rejects', () => {
  assert.deepEqual({ ...validate() }, DEFAULTS);
  assert.equal(validate({ fetch_min_interval_ms: 0 }).fetch_min_interval_ms, 0);
  assert.equal(validate({ sleeper_waiver_types: { 9: 'faab' } }).sleeper_waiver_types[9], 'faab');
  assert.ok(Object.isFrozen(validate({})));
  assert.throws(() => validate({ nope: 1 }), /unknown setting nope/);
  assert.throws(() => validate({ season: 2026 }), /season must be string/);
  assert.throws(() => validate({ sleeper_league_types: [] }), /must be a map/);
  assert.throws(() => validate({ sleeper_league_types: null }), /must be a map/);
  assert.throws(() => validate({ fetch_min_interval_ms: -1 }), /must be >= 0/);
});

test('need and IngestError', () => {
  assert.equal(need({ a: { b: 0 } }, 'a.b', 'f'), 0);
  assert.throws(() => need({ a: null }, 'a.b', 'f'), (e) => e instanceof IngestError && e.code === 'schema' && /f payload has no a.b/.test(e.message));
  assert.throws(() => need(undefined, 'a', 'f'), /no a/);
  assert.equal(new IngestError('x', 'y').detail, null);
  assert.equal(new IngestError('x', 'y', 5).detail, 5);
});
