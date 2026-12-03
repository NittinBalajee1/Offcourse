import { ArrowUpRight, Database, ShieldCheck, Zap } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { number, relative } from '../../lib/format';
import { PageHeading, RangeSelector, StatusIndicator } from '../../components/ui/Primitives';

export default function Honeypots() {
  const { data } = useWorkspace();
  const { events } = useRangeEvents();
  return (
    <div className="page">
      <PageHeading
        title="Honeypots"
        subtitle="Protocol simulators in your demonstration environment"
      >
        <RangeSelector />
      </PageHeading>
      <div className="environment-summary">
        <span>
          <ShieldCheck size={16} />
          <strong>Capstone DMZ</strong>
          <span className="muted">Isolated virtual environment</span>
        </span>
        <StatusIndicator label="2 of 2 services healthy" />
      </div>
      <div className="honeypot-list">
        {data.services.map((service) => {
          const items = events.filter((event) => event.service === service.id);
          const sessions = data.sessions.filter(
            (session) =>
              session.service === service.id &&
              items.some((event) => event.sessionId === session.id),
          );
          const operations = Object.entries(
            items.reduce<Record<string, number>>(
              (result, event) => ({
                ...result,
                [event.operation]: (result[event.operation] || 0) + 1,
              }),
              {},
            ),
          )
            .sort((a, b) => b[1] - a[1])
            .slice(0, 6);
          return (
            <article className="honeypot" key={service.id}>
              <div className="honeypot-heading">
                <div className={`service-icon large ${service.id}`}>
                  {service.id === 'mongodb' ? <Database size={23} /> : <Zap size={23} />}
                </div>
                <div>
                  <h2>{service.name}</h2>
                  <span>
                    {service.protocol}
                    <i>·</i>
                    <code>:{service.port}</code>
                    <i>·</i>
                    {service.version}
                  </span>
                </div>
                <StatusIndicator label="Healthy" />
                <Link className="button" to={`/activity?service=${service.id}`}>
                  Explore activity <ArrowUpRight size={14} />
                </Link>
              </div>
              <div className="honeypot-metrics">
                <div>
                  <span>Total connections</span>
                  <strong>{number(sessions.length)}</strong>
                </div>
                <div>
                  <span>Active sessions</span>
                  <strong>{sessions.filter((session) => session.active).length}</strong>
                </div>
                <div>
                  <span>Events in period</span>
                  <strong>{number(items.length)}</strong>
                </div>
                <div>
                  <span>Last activity</span>
                  <strong className="small-value">
                    {items[0] ? relative(items[0].timestamp) : 'No activity'}
                  </strong>
                </div>
              </div>
              <div className="honeypot-operations">
                <span className="muted text-xs">Recent operations</span>
                <div>
                  {operations.map(([operation, count]) => (
                    <Link
                      key={operation}
                      to={`/activity?service=${service.id}&operation=${operation}`}
                    >
                      <code>{operation}</code>
                      <span>{number(count)}</span>
                    </Link>
                  ))}
                </div>
              </div>
            </article>
          );
        })}
      </div>
      <div className="page-note">
        <ShieldCheck size={15} />
        <p>
          These services are frontend representations of protocol simulators. No real database or
          virtual machine is contacted, and no service configuration can be changed here.
        </p>
      </div>
    </div>
  );
}
