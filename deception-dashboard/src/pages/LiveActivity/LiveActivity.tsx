import { Download, SlidersHorizontal, X } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { csv, download, number } from '../../lib/format';
import {
  Button,
  FilterSelect,
  PageHeading,
  RangeSelector,
  SearchField,
} from '../../components/ui/Primitives';
import { EventTable } from '../../components/tables/EventTable';

export default function LiveActivity() {
  const { sourceMap, ruleMap } = useWorkspace();
  const { events } = useRangeEvents();
  const [params, setParams] = useSearchParams();
  const query = params.get('q') || '',
    service = params.get('service') || 'all',
    severity = params.get('severity') || 'all',
    type = params.get('type') || 'all',
    operation = params.get('operation') || 'all';
  const set = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value === 'all' || !value) next.delete(key);
    else next.set(key, value);
    if (key === 'service') next.delete('operation');
    setParams(next, { replace: true });
  };
  const filtered = events.filter(
    (event) =>
      (service === 'all' || event.service === service) &&
      (severity === 'all' || event.severity === severity) &&
      (type === 'all' || event.type === type) &&
      (operation === 'all' || event.operation === operation) &&
      (!params.get('source') || event.sourceId === params.get('source')) &&
      (!params.get('rule') || event.ruleId === params.get('rule')) &&
      `${sourceMap.get(event.sourceId)?.ip} ${event.id} ${event.operation} ${event.sessionId} ${event.service}`
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const operations = [
    ...new Set(
      events
        .filter((event) => service === 'all' || event.service === service)
        .map((event) => event.operation),
    ),
  ].sort();
  return (
    <div className="page">
      <PageHeading title="Live Activity" subtitle="Explore the fixed demonstration event stream">
        <RangeSelector />
        <Button
          onClick={() =>
            download(
              'deception-events.csv',
              csv([
                [
                  'Event ID',
                  'Timestamp',
                  'Source IP',
                  'Service',
                  'Operation',
                  'Severity',
                  'Status',
                  'Session',
                ],
                ...filtered.map((event) => [
                  event.id,
                  event.timestamp,
                  sourceMap.get(event.sourceId)?.ip,
                  event.service,
                  event.operation,
                  event.severity,
                  event.status,
                  event.sessionId,
                ]),
              ]),
              'text/csv',
            )
          }
        >
          <Download size={14} />
          Export events
        </Button>
      </PageHeading>
      <div className="explorer-toolbar">
        <SearchField
          value={query}
          onChange={(value) => set('q', value)}
          placeholder="Search IP, operation, session…"
          label="Search events"
        />
        <div className="filter-group">
          <FilterSelect
            label="Service"
            value={service}
            onChange={(value) => set('service', value)}
            options={[
              { value: 'all', label: 'All services' },
              { value: 'mongodb', label: 'MongoDB' },
              { value: 'redis', label: 'Redis' },
            ]}
          />
          <FilterSelect
            label="Severity"
            value={severity}
            onChange={(value) => set('severity', value)}
            options={[
              { value: 'all', label: 'All severities' },
              ...['critical', 'high', 'medium', 'low', 'info'].map((value) => ({
                value,
                label: value[0].toUpperCase() + value.slice(1),
              })),
            ]}
          />
          <FilterSelect
            label="Event type"
            value={type}
            onChange={(value) => set('type', value)}
            options={[
              { value: 'all', label: 'All event types' },
              ...['query', 'discovery', 'authentication', 'detection'].map((value) => ({
                value,
                label: value[0].toUpperCase() + value.slice(1),
              })),
            ]}
          />
          <FilterSelect
            label="Operation"
            value={operation}
            onChange={(value) => set('operation', value)}
            options={[
              { value: 'all', label: 'All operations' },
              ...operations.map((value) => ({ value, label: value })),
            ]}
          />
        </div>
      </div>
      <div className="result-summary">
        <span>
          <span className="small-status-dot" />
          {number(filtered.length)} events <span className="muted">in selected period</span>
        </span>
        <div>
          {params.get('source') && (
            <Button variant="ghost" onClick={() => set('source', '')}>
              {sourceMap.get(params.get('source')!)?.ip || 'Source filter'}
              <X size={12} />
            </Button>
          )}
          {params.get('rule') && (
            <Button variant="ghost" onClick={() => set('rule', '')}>
              {ruleMap.get(params.get('rule')!)?.name || 'Rule filter'}
              <X size={12} />
            </Button>
          )}
          {params.size > 0 && (
            <Button variant="ghost" onClick={() => setParams({})}>
              <SlidersHorizontal size={13} />
              Clear filters
            </Button>
          )}
          <span className="snapshot-label">DEMO SNAPSHOT</span>
        </div>
      </div>
      <EventTable events={filtered} onReset={() => setParams({})} />
    </div>
  );
}
