import { ChevronRight, CornerDownRight } from 'lucide-react';
import { useSearchParams } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { analysts } from '../../data/mock';
import { dateTime, displayStatus, initials, severityOrder } from '../../lib/format';
import {
  Button,
  FilterSelect,
  PageHeading,
  RangeSelector,
  SearchField,
  SeverityLabel,
} from '../../components/ui/Primitives';
import { DataTable } from '../../components/tables/DataTable';
import type { Column } from '../../components/tables/DataTable';
import type { Alert } from '../../types';

export default function Alerts() {
  const { alerts, sourceMap, ruleMap, preferences, openDetail } = useWorkspace();
  const { start, end } = useRangeEvents();
  const [params, setParams] = useSearchParams();
  const set = (key: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value === 'all' || !value) next.delete(key);
    else next.set(key, value);
    setParams(next, { replace: true });
  };
  const query = params.get('q') || '',
    severity = params.get('severity') || 'all',
    status = params.get('status') || 'all',
    analyst = params.get('analyst') || 'all';
  const period = alerts.filter(
    (alert) => Date.parse(alert.createdAt) > start && Date.parse(alert.createdAt) <= end,
  );
  const filtered = period.filter(
    (alert) =>
      (severity === 'all' || alert.severity === severity) &&
      (status === 'all' || alert.status === status) &&
      (analyst === 'all' || alert.analyst === analyst) &&
      (!params.get('rule') || alert.ruleId === params.get('rule')) &&
      `${alert.id} ${alert.title} ${sourceMap.get(alert.sourceId)?.ip} ${alert.analyst}`
        .toLowerCase()
        .includes(query.toLowerCase()),
  );
  const columns: Column<Alert>[] = [
    {
      key: 'alert',
      label: 'Alert',
      render: (alert) => (
        <div className="primary-cell">
          <strong>{alert.title}</strong>
          <span className="mono">{alert.id}</span>
        </div>
      ),
      sortValue: (alert) => alert.title,
    },
    {
      key: 'severity',
      label: 'Severity',
      render: (alert) => <SeverityLabel severity={alert.severity} />,
      sortValue: (alert) => severityOrder[alert.severity],
    },
    {
      key: 'status',
      label: 'Status',
      render: (alert) => (
        <span className={`state-tag ${alert.status}`}>{displayStatus(alert.status)}</span>
      ),
      sortValue: (alert) => alert.status,
    },
    {
      key: 'source',
      label: 'Source IP',
      render: (alert) => <span className="ip-address">{sourceMap.get(alert.sourceId)?.ip}</span>,
      sortValue: (alert) => sourceMap.get(alert.sourceId)?.ip || '',
    },
    {
      key: 'analyst',
      label: 'Assigned analyst',
      render: (alert) => (
        <span className="analyst-cell">
          {alert.analyst === 'Unassigned' ? (
            <span className="unassigned-avatar">—</span>
          ) : (
            <span className="mini-avatar">{initials(alert.analyst)}</span>
          )}
          {alert.analyst}
        </span>
      ),
      sortValue: (alert) => alert.analyst,
    },
    {
      key: 'created',
      label: 'Created',
      render: (alert) => (
        <span className="timestamp">{dateTime(alert.createdAt, preferences.timezone, true)}</span>
      ),
      sortValue: (alert) => alert.createdAt,
    },
    {
      key: 'arrow',
      label: '',
      render: () => <ChevronRight className="row-chevron" size={14} />,
      className: 'action-column',
    },
  ];
  return (
    <div className="page">
      <PageHeading title="Alerts" subtitle="Prioritize signals and record your response">
        <span className="subtle-tag">Local demo state</span>
        <RangeSelector />
      </PageHeading>
      <div className="alert-summary">
        <span>
          <i className="alert-count-dot" />
          <strong>{period.filter((alert) => alert.status === 'open').length}</strong> Open
        </span>
        <span>
          <strong>{period.filter((alert) => alert.status === 'investigating').length}</strong>{' '}
          Investigating
        </span>
        <span>
          <strong>{period.filter((alert) => alert.status === 'resolved').length}</strong> Resolved
        </span>
        <span className="muted summary-hint">Changes persist in this browser only</span>
      </div>
      <div className="explorer-toolbar">
        <SearchField
          value={query}
          onChange={(value) => set('q', value)}
          placeholder="Search alerts, source IP, analyst…"
          label="Search alerts"
        />
        <div className="filter-group">
          <FilterSelect
            label="Alert severity"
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
            label="Alert status"
            value={status}
            onChange={(value) => set('status', value)}
            options={[
              { value: 'all', label: 'All statuses' },
              ...['open', 'acknowledged', 'investigating', 'resolved'].map((value) => ({
                value,
                label: displayStatus(value),
              })),
            ]}
          />
          <FilterSelect
            label="Assigned analyst"
            value={analyst}
            onChange={(value) => set('analyst', value)}
            options={[
              { value: 'all', label: 'All analysts' },
              ...analysts.map((value) => ({ value, label: value })),
            ]}
          />
        </div>
      </div>
      <div className="result-summary">
        <span>
          {filtered.length} alerts <span className="muted">in selected period</span>
        </span>
        {params.size > 0 && (
          <Button variant="ghost" onClick={() => setParams({})}>
            Clear filters
          </Button>
        )}
      </div>
      {params.get('rule') && (
        <div className="filter-context">
          <CornerDownRight size={14} />
          Detection rule: {ruleMap.get(params.get('rule')!)?.name || params.get('rule')}
        </div>
      )}
      <DataTable
        rows={filtered}
        columns={columns}
        getId={(alert) => alert.id}
        onRow={(alert) => openDetail({ type: 'alert', id: alert.id })}
        pageSize={preferences.pageSize}
        label="alerts"
        onReset={() => setParams({})}
        defaultSort={{ key: 'severity', direction: 'desc' }}
      />
    </div>
  );
}
