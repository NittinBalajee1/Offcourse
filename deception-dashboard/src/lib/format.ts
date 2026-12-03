import { format, formatDistanceStrict } from 'date-fns';
import { DEMO_NOW } from '../data/mock';
import type { Severity } from '../types';

export const severityOrder: Record<Severity, number> = {
  critical: 5,
  high: 4,
  medium: 3,
  low: 2,
  info: 1,
};
export const number = (value: number) => new Intl.NumberFormat('en-US').format(value);
export const relative = (value: string) => `${formatDistanceStrict(new Date(value), DEMO_NOW)} ago`;
export function dateTime(value: string, zone = 'UTC', full = false) {
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: zone,
    ...(full ? { month: 'short', day: '2-digit' } : {}),
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  }).format(new Date(value));
}
export const dayLabel = (value: string) => format(new Date(value), 'MMM d, yyyy');
export const displayStatus = (status: string) =>
  ({
    in_progress: 'In progress',
    acknowledged: 'Acknowledged',
    investigating: 'Investigating',
    observed: 'Observed',
    blocked: 'Blocked',
    open: 'Open',
    resolved: 'Resolved',
    closed: 'Closed',
  })[status] || status;
export const initials = (name: string) =>
  name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join('')
    .toUpperCase();
export function download(name: string, content: string, type = 'application/json') {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function csv(rows: unknown[][]) {
  return rows
    .map((row) =>
      row
        .map((value) => {
          let cell = String(value ?? '');
          if (/^[=+@-]/.test(cell)) cell = `'${cell}`;
          return `"${cell.replaceAll('"', '""')}"`;
        })
        .join(','),
    )
    .join('\r\n');
}
