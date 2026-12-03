import { DAY, DEMO_NOW, events, sessions } from '../data/mock';
import type { SecurityEvent, Severity, TimeRange } from '../types';

export const rangeMs: Record<TimeRange, number> = {
  '1h': 3_600_000,
  '6h': 21_600_000,
  '24h': DAY,
  '7d': 7 * DAY,
};
export const rangeLabels: Record<TimeRange, string> = {
  '1h': 'Last hour',
  '6h': 'Last 6 hours',
  '24h': 'Last 24 hours',
  '7d': 'Last 7 days',
};
export function inRange(items: SecurityEvent[], range: TimeRange, offset = 0) {
  const end = DEMO_NOW.getTime() - offset * rangeMs[range];
  const start = end - rangeMs[range];
  return items.filter((event) => {
    const time = Date.parse(event.timestamp);
    return time > start && time <= end;
  });
}
export function activityBins(
  items: SecurityEvent[],
  range: TimeRange,
  snapshotAt = DEMO_NOW.toISOString(),
) {
  const count = range === '1h' ? 12 : range === '6h' ? 18 : range === '24h' ? 24 : 28;
  const start = Date.parse(snapshotAt) - rangeMs[range];
  const interval = rangeMs[range] / count;
  const bins = Array.from({ length: count }, (_, index) => ({
    timestamp: new Date(start + index * interval).toISOString(),
    mongodb: 0,
    redis: 0,
    total: 0,
  }));
  for (const event of items) {
    const index = Math.min(
      count - 1,
      Math.max(0, Math.floor((Date.parse(event.timestamp) - start) / interval)),
    );
    bins[index][event.service]++;
    bins[index].total++;
  }
  return bins;
}
export function severityDistribution(items: SecurityEvent[]) {
  return (['critical', 'high', 'medium', 'low', 'info'] as Severity[]).map((severity) => ({
    severity,
    count: items.filter((event) => event.severity === severity).length,
  }));
}
export function metrics(range: TimeRange) {
  const current = inRange(events, range);
  const previous = inRange(events, range, 1);
  return {
    current,
    previous,
    total: current.length,
    uniqueSources: new Set(current.map((event) => event.sourceId)).size,
    activeSessions: sessions.filter(
      (session) => session.active && current.some((event) => event.sessionId === session.id),
    ).length,
    change: previous.length
      ? Math.round(((current.length - previous.length) / previous.length) * 1000) / 10
      : null,
  };
}
