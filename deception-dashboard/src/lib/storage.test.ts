import assert from 'node:assert/strict';
import { test } from 'node:test';
import { initialAlerts, initialInvestigations } from '../data/mock';
import {
  defaultPreferences,
  readStored,
  validAlerts,
  validCases,
  validPreferences,
} from './storage';

test('valid persisted edits are restored and preserve demo identities', () => {
  const edited = initialAlerts.map((alert, index) =>
    index === 0
      ? {
          ...alert,
          status: 'acknowledged' as const,
          notes: [
            {
              id: 'local-note',
              text: 'Reviewed sample evidence',
              author: 'Demo analyst',
              timestamp: '2026-11-12T14:30:00Z',
            },
          ],
        }
      : alert,
  );
  const loaded = readStored(
    { getItem: () => JSON.stringify({ version: 1, value: edited }) },
    'test',
    initialAlerts,
    validAlerts,
  );
  assert.equal(loaded.error, null);
  assert.equal(loaded.value[0].status, 'acknowledged');
  assert.equal(loaded.value[0].notes[0].text, 'Reviewed sample evidence');
  assert.ok(validCases(initialInvestigations));
  assert.ok(validPreferences(defaultPreferences));
});
test('corrupt, incompatible, and unavailable storage safely falls back', () => {
  for (const raw of [
    'not json',
    JSON.stringify({ version: 2, value: defaultPreferences }),
    JSON.stringify({ version: 1, value: { name: 'missing fields' } }),
  ]) {
    const result = readStored({ getItem: () => raw }, 'test', defaultPreferences, validPreferences);
    assert.deepEqual(result.value, defaultPreferences);
    assert.ok(result.error);
  }
  const failed = readStored(
    {
      getItem: () => {
        throw new Error('storage denied');
      },
    },
    'test',
    initialAlerts,
    validAlerts,
  );
  assert.deepEqual(failed.value, initialAlerts);
  assert.ok(failed.error);
});
test('validators reject malformed notes, statuses, settings and oversized collections', () => {
  assert.equal(validAlerts([{ ...initialAlerts[0], status: 'real-server-modified' }]), false);
  assert.equal(
    validAlerts([{ ...initialAlerts[0], notes: [{ text: 'missing author and timestamp' }] }]),
    false,
  );
  assert.equal(validCases([{ ...initialInvestigations[0], eventIds: 'not-an-array' }]), false);
  assert.equal(validPreferences({ ...defaultPreferences, pageSize: 999 }), false);
  assert.equal(validPreferences({ ...defaultPreferences, pageSize: '10' }), false);
  assert.equal(validPreferences({ ...defaultPreferences, theme: 'neon' }), false);
  assert.equal(validAlerts(Array.from({ length: 101 }, () => initialAlerts[0])), false);
});
