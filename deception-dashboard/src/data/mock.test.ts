import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  events,
  initialAlerts,
  initialInvestigations,
  sessions,
  sources,
  rules,
  DEMO_NOW,
} from './mock';
import { activityBins, inRange, severityDistribution } from '../lib/selectors';

test('the fixed event snapshot has exact current and previous period totals', () => {
  assert.equal(events.length, 8025);
  assert.equal(inRange(events, '24h').length, 1284);
  assert.equal(inRange(events, '24h', 1).length, 1097);
  assert.equal(new Set(events.map((event) => event.id)).size, events.length);
  assert.ok(events.every((event) => Date.parse(event.timestamp) <= DEMO_NOW.getTime()));
});
test('events, sessions and documentation sources form a consistent graph', () => {
  for (const event of events) {
    const session = sessions.find((item) => item.id === event.sessionId);
    assert.ok(session);
    assert.equal(session.sourceId, event.sourceId);
    assert.equal(session.service, event.service);
    assert.ok(session.eventIds.includes(event.id));
    assert.ok(sources.some((source) => source.id === event.sourceId));
    if (event.ruleId) assert.ok(rules.some((rule) => rule.id === event.ruleId));
  }
  assert.ok(sources.every((source) => /^(192\.0\.2|198\.51\.100|203\.0\.113)\./.test(source.ip)));
});
test('all chart and severity totals reconcile to the filtered dataset', () => {
  for (const range of ['1h', '6h', '24h', '7d'] as const) {
    const selected = inRange(events, range);
    const bins = activityBins(selected, range);
    assert.equal(
      bins.reduce((sum, bin) => sum + bin.total, 0),
      selected.length,
    );
    assert.equal(
      bins.reduce((sum, bin) => sum + bin.mongodb, 0),
      selected.filter((event) => event.service === 'mongodb').length,
    );
    assert.equal(
      severityDistribution(selected).reduce((sum, item) => sum + item.count, 0),
      selected.length,
    );
  }
  const totals = activityBins(inRange(events, '24h'), '24h').map((bin) => bin.total);
  assert.ok(
    Math.max(...totals) - Math.min(...totals) > 20,
    'fixed event density should contain real quiet and busy intervals',
  );
});
test('alert and investigation links point to matching existing records', () => {
  for (const alert of initialAlerts) {
    assert.ok(alert.eventIds.length);
    for (const id of alert.eventIds) {
      const event = events.find((item) => item.id === id);
      assert.ok(event);
      assert.equal(event.sourceId, alert.sourceId);
      assert.equal(event.ruleId, alert.ruleId);
    }
  }
  for (const item of initialInvestigations) {
    assert.ok(
      item.eventIds.every((id) =>
        events.some((event) => event.id === id && item.sourceIds.includes(event.sourceId)),
      ),
    );
    assert.ok(item.alertIds.every((id) => initialAlerts.some((alert) => alert.id === id)));
  }
});
