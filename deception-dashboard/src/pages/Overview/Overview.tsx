import { ArrowRight, ArrowUpRight, Clock3, Database, Network, Zap } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { dateTime, number, relative } from '../../lib/format';
import {
  PageHeading,
  Metric,
  RangeSelector,
  StatusIndicator,
} from '../../components/ui/Primitives';
import { ActivityChart } from '../../components/charts/ActivityChart';
import { EventTable } from '../../components/tables/EventTable';

export default function Overview() {
  const { data, alerts, range, preferences } = useWorkspace();
  const { events, previous, start, end } = useRangeEvents();
  const active = data.sessions.filter(
    (session) => session.active && events.some((event) => event.sessionId === session.id),
  );
  const currentAlerts = alerts.filter(
    (alert) =>
      alert.status !== 'resolved' &&
      Date.parse(alert.createdAt) > start &&
      Date.parse(alert.createdAt) <= end,
  );
  const prevActive = new Set(
    previous
      .filter((event) => Date.parse(event.timestamp) > start - 30 * 60_000)
      .map((event) => event.sessionId),
  ).size;
  const prevAlerts = alerts.filter(
    (alert) =>
      alert.status !== 'resolved' &&
      Date.parse(alert.createdAt) > start - (end - start) &&
      Date.parse(alert.createdAt) <= start,
  ).length;
  const delta = (current: number, previous: number) =>
    current === previous
      ? 'No change'
      : `${Math.abs(current - previous)} ${current > previous ? 'more' : 'fewer'}`;
  const hasPrevious = previous.length > 0;
  const change = previous.length
    ? ((events.length - previous.length) / previous.length) * 100
    : null;
  const sources = new Set(events.map((event) => event.sourceId));
  const prevSources = new Set(previous.map((event) => event.sourceId));
  return (
    <div className="page overview-page">
      <PageHeading title="Overview" subtitle="Security activity across your deception environment">
        <span className="environment-status">
          <StatusIndicator label="All systems operational" />
        </span>
        <RangeSelector />
      </PageHeading>
      <div className="metric-strip">
        <Metric
          label="Total events"
          value={number(events.length)}
          comparison={change !== null ? `${Math.abs(change).toFixed(1)}%` : undefined}
          positive={change !== null && change >= 0}
          detail={change === null ? 'Full demo window' : 'vs. previous period'}
        />
        <Metric
          label="Active sessions"
          value={number(active.length)}
          comparison={hasPrevious ? delta(active.length, prevActive) : undefined}
          detail={hasPrevious ? 'vs. prior 30-minute window' : 'Active in the last 30 minutes'}
        />
        <Metric
          label="Unique sources"
          value={number(sources.size)}
          comparison={hasPrevious ? delta(sources.size, prevSources.size) : undefined}
          detail={hasPrevious ? 'vs. previous period' : 'Documentation-range addresses'}
        />
        <Metric
          label="Open alerts"
          value={number(currentAlerts.length)}
          comparison={hasPrevious ? delta(currentAlerts.length, prevAlerts) : undefined}
          detail={hasPrevious ? 'vs. previous period' : 'In selected period'}
        />
      </div>
      <div className="overview-main">
        <section className="activity-panel">
          <ActivityChart events={events} />
          <div className="chart-bottom-caption">
            <span>
              Events per{' '}
              {range === '1h'
                ? '5-minute'
                : range === '6h'
                  ? '20-minute'
                  : range === '24h'
                    ? 'hour'
                    : '6-hour'}{' '}
              interval
            </span>
            <span>{preferences.timezone === 'UTC' ? 'UTC' : 'India Standard Time'}</span>
          </div>
        </section>
        <aside className="service-status-panel">
          <div className="section-heading">
            <h2>Service status</h2>
            <span className="count-label">2 / 2 healthy</span>
          </div>
          {data.services.map((service) => {
            const serviceEvents = events.filter((event) => event.service === service.id);
            const count = active.filter((session) => session.service === service.id).length;
            return (
              <div className="service-status-item" key={service.id}>
                <div className="service-status-title">
                  <span className={`service-icon ${service.id}`}>
                    {service.id === 'mongodb' ? <Database size={17} /> : <Zap size={17} />}
                  </span>
                  <div>
                    <strong>{service.name}</strong>
                    <span className="mono">TCP {service.port}</span>
                  </div>
                  <span className="healthy-dot" title="Mock service healthy" />
                </div>
                <dl>
                  <div>
                    <dt>State</dt>
                    <dd>
                      <StatusIndicator label="Healthy" />
                    </dd>
                  </div>
                  <div>
                    <dt>Active connections</dt>
                    <dd>{number(count)}</dd>
                  </div>
                  <div>
                    <dt>Last event</dt>
                    <dd>{serviceEvents[0] ? relative(serviceEvents[0].timestamp) : 'No events'}</dd>
                  </div>
                </dl>
              </div>
            );
          })}
          <Link className="service-status-link" to="/honeypots">
            Manage your environment <ArrowUpRight size={14} />
          </Link>
        </aside>
      </div>
      <section className="recent-activity">
        <div className="section-heading section-heading-spaced">
          <div>
            <h2>Recent activity</h2>
            <p className="section-description">The latest events in your selected period</p>
          </div>
          <Link to="/activity" className="button ghost">
            View all activity <ArrowRight size={14} />
          </Link>
        </div>
        <EventTable events={events} compact limit={8} />
      </section>
      <div className="overview-footnote">
        <span>
          <Clock3 size={13} /> Snapshot {dateTime(data.snapshotAt, preferences.timezone, true)}{' '}
          {preferences.timezone === 'UTC' ? 'UTC' : 'IST'}
        </span>
        <span>
          <Network size={13} /> All source addresses and intelligence are fictional
        </span>
      </div>
    </div>
  );
}
