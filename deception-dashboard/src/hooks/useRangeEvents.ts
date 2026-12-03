import { useMemo } from 'react';
import { useWorkspace } from '../app/context';
import { rangeMs } from '../lib/selectors';

export function useRangeEvents() {
  const { data, range } = useWorkspace();
  return useMemo(() => {
    const end = Date.parse(data.snapshotAt);
    const start = end - rangeMs[range];
    const current = data.events.filter(
      (event) => Date.parse(event.timestamp) > start && Date.parse(event.timestamp) <= end,
    );
    const previous = data.events.filter(
      (event) =>
        Date.parse(event.timestamp) > start - rangeMs[range] &&
        Date.parse(event.timestamp) <= start,
    );
    return { events: current, previous, start, end };
  }, [data, range]);
}
