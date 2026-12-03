import type { Alert, Investigation, Preferences } from '../types';

export const defaultPreferences: Preferences = {
  name: 'Alex Morgan',
  email: 'alex.morgan@example.invalid',
  theme: 'dark',
  timezone: 'UTC',
  compact: false,
  pageSize: 10,
  criticalNotifications: true,
  assignmentNotifications: true,
  digest: false,
};
const object = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);
const text = (value: unknown, max = 200) => typeof value === 'string' && value.length <= max;
const timestamp = (value: unknown) =>
  typeof value === 'string' && Number.isFinite(Date.parse(value));
const stringList = (value: unknown) =>
  Array.isArray(value) && value.length <= 100 && value.every((item) => text(item));
const notes = (value: unknown) =>
  Array.isArray(value) &&
  value.length <= 200 &&
  value.every(
    (note) =>
      object(note) &&
      text(note.id) &&
      text(note.text, 1500) &&
      text(note.author, 80) &&
      timestamp(note.timestamp),
  );
const severity = (value: unknown) =>
  ['critical', 'high', 'medium', 'low', 'info'].includes(String(value));
export function validPreferences(value: unknown): value is Preferences {
  return (
    object(value) &&
    text(value.name, 80) &&
    text(value.email, 120) &&
    ['dark', 'light', 'system'].includes(String(value.theme)) &&
    ['UTC', 'Asia/Kolkata'].includes(String(value.timezone)) &&
    typeof value.compact === 'boolean' &&
    typeof value.pageSize === 'number' &&
    [10, 20, 50].includes(value.pageSize) &&
    typeof value.criticalNotifications === 'boolean' &&
    typeof value.assignmentNotifications === 'boolean' &&
    typeof value.digest === 'boolean'
  );
}
export function validAlerts(value: unknown): value is Alert[] {
  return (
    Array.isArray(value) &&
    value.length <= 100 &&
    value.every(
      (alert) =>
        object(alert) &&
        text(alert.id) &&
        text(alert.title) &&
        severity(alert.severity) &&
        ['open', 'acknowledged', 'investigating', 'resolved'].includes(String(alert.status)) &&
        text(alert.analyst, 80) &&
        text(alert.sourceId) &&
        text(alert.ruleId) &&
        stringList(alert.eventIds) &&
        timestamp(alert.createdAt) &&
        timestamp(alert.updatedAt) &&
        notes(alert.notes),
    )
  );
}
export function validCases(value: unknown): value is Investigation[] {
  return (
    Array.isArray(value) &&
    value.length <= 200 &&
    value.every(
      (item) =>
        object(item) &&
        text(item.id) &&
        text(item.title, 120) &&
        text(item.summary, 2000) &&
        severity(item.severity) &&
        ['open', 'in_progress', 'closed'].includes(String(item.status)) &&
        text(item.analyst, 80) &&
        stringList(item.sourceIds) &&
        stringList(item.eventIds) &&
        stringList(item.alertIds) &&
        timestamp(item.createdAt) &&
        timestamp(item.updatedAt) &&
        notes(item.notes) &&
        stringList(item.findings),
    )
  );
}
export function readStored<T>(
  storage: Pick<Storage, 'getItem'>,
  key: string,
  initial: T,
  validate: (value: unknown) => value is T,
): { value: T; error: string | null } {
  try {
    const raw = storage.getItem(key);
    if (!raw) return { value: initial, error: null };
    const saved: unknown = JSON.parse(raw);
    if (object(saved) && saved.version === 1 && validate(saved.value))
      return { value: saved.value, error: null };
    return {
      value: initial,
      error: 'Incompatible saved demo state was ignored. Default values are shown.',
    };
  } catch {
    return {
      value: initial,
      error: 'Browser storage is unavailable or unreadable. Changes may last only in this tab.',
    };
  }
}
