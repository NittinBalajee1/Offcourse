import { ChevronRight } from 'lucide-react';
import { useWorkspace } from '../../app/context';
import { dateTime } from '../../lib/format';
import type { SecurityEvent } from '../../types';
import { ServiceLabel, SeverityLabel } from './Primitives';

export function EventFeed({ events }: { events: SecurityEvent[] }) {
  const { openDetail, sourceMap, preferences } = useWorkspace();
  if (!events.length) return <p className="quiet-empty">No linked events in this period.</p>;
  return (
    <div className="event-feed">
      {events.map((event) => (
        <button key={event.id} onClick={() => openDetail({ type: 'event', id: event.id })}>
          <div>
            <span className="feed-title">
              <code>{event.operation}</code>
              <ServiceLabel service={event.service} />
            </span>
            <span className="feed-meta">
              {sourceMap.get(event.sourceId)?.ip} <i>·</i>{' '}
              {dateTime(event.timestamp, preferences.timezone)}
            </span>
          </div>
          <SeverityLabel severity={event.severity} />
          <ChevronRight size={14} />
        </button>
      ))}
    </div>
  );
}
