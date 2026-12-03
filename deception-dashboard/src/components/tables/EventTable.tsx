import { ChevronRight } from 'lucide-react';
import { useWorkspace } from '../../app/context';
import { dateTime, displayStatus, severityOrder } from '../../lib/format';
import type { SecurityEvent } from '../../types';
import { ServiceLabel, SeverityLabel } from '../ui/Primitives';
import { DataTable } from './DataTable';
import type { Column } from './DataTable';

export function EventTable({
  events,
  compact = false,
  limit,
  onReset,
}: {
  events: SecurityEvent[];
  compact?: boolean;
  limit?: number;
  onReset?: () => void;
}) {
  const { preferences, sourceMap, openDetail } = useWorkspace();
  const columns: Column<SecurityEvent>[] = [
    {
      key: 'timestamp',
      label: 'Timestamp',
      render: (event) => (
        <span className="timestamp">
          {dateTime(event.timestamp, preferences.timezone)}
          <span className="timestamp-date">
            {new Intl.DateTimeFormat('en-GB', {
              timeZone: preferences.timezone,
              month: 'short',
              day: '2-digit',
            }).format(new Date(event.timestamp))}
          </span>
        </span>
      ),
      sortValue: (event) => event.timestamp,
    },
    {
      key: 'source',
      label: 'Source IP',
      render: (event) => (
        <span className="ip-address">{sourceMap.get(event.sourceId)?.ip || 'Unknown'}</span>
      ),
      sortValue: (event) => sourceMap.get(event.sourceId)?.ip || '',
    },
    {
      key: 'service',
      label: 'Service',
      render: (event) => <ServiceLabel service={event.service} />,
      sortValue: (event) => event.service,
    },
    {
      key: 'operation',
      label: 'Operation',
      render: (event) => <code className="operation">{event.operation}</code>,
      sortValue: (event) => event.operation,
    },
    {
      key: 'severity',
      label: 'Severity',
      render: (event) => <SeverityLabel severity={event.severity} />,
      sortValue: (event) => severityOrder[event.severity],
    },
    compact
      ? {
          key: 'status',
          label: 'Status',
          render: (event) => (
            <span className={`event-status ${event.status}`}>{displayStatus(event.status)}</span>
          ),
          sortValue: (event) => event.status,
        }
      : {
          key: 'session',
          label: 'Session ID',
          render: (event) => <span className="session-id">{event.sessionId}</span>,
          sortValue: (event) => event.sessionId,
        },
    {
      key: 'inspect',
      label: '',
      render: () => <ChevronRight className="row-chevron" size={15} />,
      className: 'action-column',
    },
  ];
  return (
    <DataTable
      rows={limit ? events.slice(0, limit) : events}
      columns={columns}
      getId={(event) => event.id}
      onRow={(event) => openDetail({ type: 'event', id: event.id })}
      paginated={!limit}
      pageSize={preferences.pageSize}
      label="events"
      onReset={onReset}
      defaultSort={{ key: 'timestamp', direction: 'desc' }}
    />
  );
}
