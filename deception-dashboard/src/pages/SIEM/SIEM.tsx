import { ArrowRight, ChevronRight, ShieldCheck } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useWorkspace } from '../../app/context';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { activityBins, severityDistribution } from '../../lib/selectors';
import { number, severityOrder } from '../../lib/format';
import { Metric, PageHeading, RangeSelector, SeverityLabel } from '../../components/ui/Primitives';
import { DataTable } from '../../components/tables/DataTable';
import type { Column } from '../../components/tables/DataTable';
import type { DetectionRule } from '../../types';
import { EventFeed } from '../../components/ui/EventFeed';

export default function SIEM() {
  const { data, alerts, range, openDetail, eventMap, preferences } = useWorkspace();
  const { events, start, end } = useRangeEvents();
  const navigate = useNavigate();
  const detections = events.filter((event) => event.ruleId);
  const distribution = severityDistribution(events);
  const matchingAlerts = alerts.filter(
    (alert) => Date.parse(alert.createdAt) > start && Date.parse(alert.createdAt) <= end,
  );
  const trend = activityBins(
    matchingAlerts.map((alert) => ({
      ...eventMap.get(alert.eventIds[0])!,
      timestamp: alert.createdAt,
    })),
    range,
    data.snapshotAt,
  );
  const columns: Column<DetectionRule>[] = [
    {
      key: 'name',
      label: 'Detection rule',
      render: (rule) => (
        <span className="rule-title">
          <ShieldCheck size={14} />
          {rule.name}
        </span>
      ),
      sortValue: (rule) => rule.name,
    },
    {
      key: 'category',
      label: 'Category',
      render: (rule) => <span className="muted">{rule.category}</span>,
      sortValue: (rule) => rule.category,
    },
    {
      key: 'severity',
      label: 'Severity',
      render: (rule) => <SeverityLabel severity={rule.severity} />,
      sortValue: (rule) => severityOrder[rule.severity],
    },
    {
      key: 'triggers',
      label: 'Triggers',
      render: (rule) => (
        <span className="tabular">
          {number(detections.filter((event) => event.ruleId === rule.id).length)}
        </span>
      ),
      sortValue: (rule) => detections.filter((event) => event.ruleId === rule.id).length,
    },
    {
      key: 'state',
      label: 'Status',
      render: () => <span className="state-tag enabled">Enabled</span>,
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
      <PageHeading title="SIEM" subtitle="Detection coverage and signals worth a closer look">
        <span className="subtle-tag">Simulated detections</span>
        <RangeSelector />
      </PageHeading>
      <div className="metric-strip">
        <Metric
          label="Events analyzed"
          value={number(events.length)}
          detail="Across both simulated services"
        />
        <Metric
          label="Detection matches"
          value={number(detections.length)}
          detail={`${new Set(detections.map((event) => event.sourceId)).size} distinct fictional sources`}
        />
        <Metric
          label="Enabled rules"
          value={String(data.rules.filter((rule) => rule.enabled).length)}
          detail="Fixed demonstration logic"
        />
        <Metric
          label="Alerts generated"
          value={String(matchingAlerts.length)}
          detail="In the selected period"
        />
      </div>
      <div className="siem-charts">
        <section className="severity-panel">
          <div className="section-heading">
            <h2>Severity distribution</h2>
            <span className="count-label">{number(events.length)} events</span>
          </div>
          <div className="severity-bars">
            {distribution.map((item) => (
              <button
                key={item.severity}
                onClick={() => navigate(`/activity?severity=${item.severity}`)}
              >
                <SeverityLabel severity={item.severity} />
                <span className="bar-track">
                  <i
                    className={item.severity}
                    style={{
                      width: `${events.length ? Math.max(1, (item.count / events.length) * 100) : 0}%`,
                    }}
                  />
                </span>
                <strong>{number(item.count)}</strong>
              </button>
            ))}
          </div>
        </section>
        <section className="alert-trend-panel">
          <div className="section-heading">
            <h2>Alert trends</h2>
            <span className="count-label">{matchingAlerts.length} alerts</span>
          </div>
          <div
            className="alert-chart"
            role="img"
            aria-label={`${matchingAlerts.length} demo alerts in selected period`}
          >
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={trend}
                margin={{ top: 15, left: -25, right: 10, bottom: 0 }}
                accessibilityLayer
              >
                <CartesianGrid vertical={false} stroke="var(--border)" strokeDasharray="3 5" />
                <XAxis
                  dataKey="timestamp"
                  tickFormatter={(value) =>
                    new Intl.DateTimeFormat('en-GB', {
                      timeZone: preferences.timezone,
                      hour: '2-digit',
                      minute: '2-digit',
                      hour12: false,
                    }).format(new Date(value))
                  }
                  minTickGap={45}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: 'var(--muted)', fontSize: 10 }}
                />
                <YAxis
                  allowDecimals={false}
                  axisLine={false}
                  tickLine={false}
                  tick={{ fill: 'var(--muted)', fontSize: 10 }}
                />
                <Tooltip
                  content={({ active, payload }) =>
                    active && payload.length ? (
                      <div className="chart-tooltip">
                        <strong>{payload[0].value} alerts</strong>
                      </div>
                    ) : null
                  }
                />
                <Line
                  dataKey="total"
                  type="monotone"
                  stroke="#a3b8a0"
                  strokeWidth={1.8}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>
      <section>
        <div className="section-heading section-heading-spaced">
          <div>
            <h2>Detection rules</h2>
            <p className="section-description">Review the logic behind each signal</p>
          </div>
          <span className="count-label">{data.rules.length} rules</span>
        </div>
        <DataTable
          rows={data.rules}
          columns={columns}
          getId={(rule) => rule.id}
          onRow={(rule) => openDetail({ type: 'rule', id: rule.id })}
          paginated={false}
          label="detection rules"
        />
      </section>
      <section className="detections-section">
        <div className="section-heading">
          <h2>Recent detections</h2>
          <Link className="button ghost" to="/alerts">
            Review alerts <ArrowRight size={14} />
          </Link>
        </div>
        <EventFeed events={detections.slice(0, 4)} />
      </section>
    </div>
  );
}
