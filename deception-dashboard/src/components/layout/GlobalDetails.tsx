import { ArrowUpRight, Clock3, ExternalLink, ShieldCheck } from 'lucide-react';
import { Link, useNavigate } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { rawEvent } from '../../data/mock';
import { analysts } from '../../data/mock';
import { dateTime, displayStatus, number, relative } from '../../lib/format';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { Drawer } from '../ui/Drawer';
import { Button, CopyButton, NoteComposer, ServiceLabel, SeverityLabel } from '../ui/Primitives';
import { EventFeed } from '../ui/EventFeed';
import type { AnalystNote, SecurityEvent } from '../../types';

function JsonView({ value }: { value: unknown }) {
  const raw = JSON.stringify(value, null, 2);
  const parts = raw.split(
    /("(?:\\.|[^"\\])*"(?=\s*:)|"(?:\\.|[^"\\])*"|\btrue\b|\bfalse\b|\bnull\b|-?\d+(?:\.\d+)?)/g,
  );
  return (
    <pre className="json-view">
      <code>
        {parts.map((part, index) => (
          <span
            key={index}
            className={
              part.startsWith('"')
                ? raw.includes(`${part}:`)
                  ? 'json-key'
                  : 'json-string'
                : /^(true|false|null|\d)/.test(part)
                  ? 'json-value'
                  : undefined
            }
          >
            {part}
          </span>
        ))}
      </code>
    </pre>
  );
}
export function NotesList({ notes }: { notes: AnalystNote[] }) {
  const { preferences } = useWorkspace();
  return (
    <div className="notes-list">
      {notes.length ? (
        notes.map((note) => (
          <article key={note.id}>
            <div>
              <strong>{note.author}</strong>
              <time dateTime={note.timestamp}>
                {dateTime(note.timestamp, preferences.timezone, true)}
              </time>
            </div>
            <p>{note.text}</p>
          </article>
        ))
      ) : (
        <p className="quiet-empty">No notes yet. Add your first observation below.</p>
      )}
    </div>
  );
}
export function GlobalDetails() {
  const workspace = useWorkspace();
  const {
    detail,
    detailHistory,
    closeDetail,
    backDetail,
    eventMap,
    sourceMap,
    sessionMap,
    ruleMap,
    data,
    alerts,
    cases,
    openDetail,
    preferences,
    updateAlert,
  } = workspace;
  const { events: periodEvents } = useRangeEvents();
  const navigate = useNavigate();
  if (!detail) return null;
  let title = '',
    eyebrow = '',
    content;
  if (detail.type === 'event') {
    const event = eventMap.get(detail.id);
    if (event) {
      const source = sourceMap.get(event.sourceId);
      const session = sessionMap.get(event.sessionId);
      const related = (session?.eventIds || [])
        .filter((id) => id !== event.id)
        .map((id) => eventMap.get(id))
        .filter((item): item is SecurityEvent => Boolean(item))
        .slice(0, 4);
      title = event.operation;
      eyebrow = event.id;
      content = (
        <>
          <div className="detail-tags">
            <ServiceLabel service={event.service} />
            <SeverityLabel severity={event.severity} />
            <span className={`event-status ${event.status}`}>{displayStatus(event.status)}</span>
          </div>
          <dl className="metadata-grid">
            <div>
              <dt>Timestamp</dt>
              <dd>
                {dateTime(event.timestamp, preferences.timezone, true)}{' '}
                <small>{preferences.timezone === 'UTC' ? 'UTC' : 'IST'}</small>
              </dd>
            </div>
            <div>
              <dt>Event type</dt>
              <dd className="capitalize">{event.type}</dd>
            </div>
            <div>
              <dt>Source address</dt>
              <dd>
                <button
                  className="text-link mono"
                  onClick={() => openDetail({ type: 'source', id: event.sourceId })}
                >
                  {source?.ip}
                  <ArrowUpRight size={12} />
                </button>
              </dd>
            </div>
            <div>
              <dt>Session</dt>
              <dd className="mono">{event.sessionId}</dd>
            </div>
          </dl>
          {event.ruleId && (
            <div className="detail-notice">
              <ShieldCheck size={16} />
              <div>
                <strong>Detection matched</strong>
                <button
                  className="text-link"
                  onClick={() => openDetail({ type: 'rule', id: event.ruleId! })}
                >
                  {ruleMap.get(event.ruleId)?.name}
                  <ArrowUpRight size={12} />
                </button>
              </div>
            </div>
          )}
          <section className="drawer-section">
            <h3>Source information</h3>
            <div className="source-summary">
              <span className="country-code">{source?.countryCode}</span>
              <div>
                <strong>{source?.country}</strong>
                <p>
                  AS{source?.asn} · {source?.organization}
                </p>
              </div>
            </div>
            <p className="fine-print">
              Documentation-reserved IP. Location and network metadata are fictional.
            </p>
          </section>
          <section className="drawer-section">
            <div className="section-heading">
              <h3>Raw event</h3>
              <CopyButton text={JSON.stringify(rawEvent(event), null, 2)} />
            </div>
            <JsonView value={rawEvent(event)} />
          </section>
          <section className="drawer-section">
            <div className="section-heading">
              <h3>Related session activity</h3>
              <span className="count-label">{session?.eventIds.length || 0} events</span>
            </div>
            <EventFeed events={related} />
          </section>
        </>
      );
    }
  } else if (detail.type === 'source') {
    const source = sourceMap.get(detail.id);
    if (source) {
      const all = data.events.filter((event) => event.sourceId === source.id);
      const current = periodEvents.filter((event) => event.sourceId === source.id);
      const linkedCases = cases.filter((item) => item.sourceIds.includes(source.id));
      const linkedAlerts = alerts.filter((alert) => alert.sourceId === source.id);
      const operations = Object.entries(
        current.reduce<Record<string, number>>(
          (result, event) => ({ ...result, [event.operation]: (result[event.operation] || 0) + 1 }),
          {},
        ),
      )
        .sort((a, b) => b[1] - a[1])
        .slice(0, 5);
      title = source.ip;
      eyebrow = 'Source profile';
      content = (
        <>
          <div className="detail-tags">
            <span className="country-tag">
              {source.countryCode} · {source.country}
            </span>
            <SeverityLabel severity={source.risk} />
          </div>
          <p className="detail-description">
            A fictional source in the documentation address space. This profile describes observed
            demo activity, not a person.
          </p>
          <div className="source-profile-stats">
            <div>
              <span>Events in period</span>
              <strong>{number(current.length)}</strong>
            </div>
            <div>
              <span>Linked alerts</span>
              <strong>{linkedAlerts.length}</strong>
            </div>
            <div>
              <span>Investigations</span>
              <strong>{linkedCases.length}</strong>
            </div>
          </div>
          <section className="drawer-section">
            <h3>Network information</h3>
            <dl className="metadata-grid">
              <div>
                <dt>Approximate origin</dt>
                <dd>
                  {source.city}, {source.country}
                </dd>
              </div>
              <div>
                <dt>Autonomous system</dt>
                <dd className="mono">AS{source.asn}</dd>
              </div>
              <div>
                <dt>Organization</dt>
                <dd>{source.organization}</dd>
              </div>
              <div>
                <dt>First seen</dt>
                <dd>
                  {dateTime(all.at(-1)?.timestamp || data.snapshotAt, preferences.timezone, true)}
                </dd>
              </div>
              <div>
                <dt>Last seen</dt>
                <dd>{relative(all[0]?.timestamp || data.snapshotAt)}</dd>
              </div>
              <div>
                <dt>Services</dt>
                <dd className="inline-services">
                  {[...new Set(all.map((event) => event.service))].map((service) => (
                    <ServiceLabel key={service} service={service} />
                  ))}
                </dd>
              </div>
            </dl>
            <p className="fine-print">
              IP geolocation is approximate and does not identify an individual. All locations and
              ASNs in this demo are fictional.
            </p>
          </section>
          <section className="drawer-section">
            <h3>Observed operations</h3>
            <div className="operation-summary">
              {operations.map(([operation, count]) => (
                <div key={operation}>
                  <code>{operation}</code>
                  <span>{number(count)}</span>
                </div>
              ))}
            </div>
          </section>
          <section className="drawer-section">
            <div className="section-heading">
              <h3>Recent activity</h3>
              <span className="count-label">Selected period</span>
            </div>
            <EventFeed events={current.slice(0, 5)} />
          </section>
          <section className="drawer-section">
            <h3>Associated alerts</h3>
            {linkedAlerts.length ? (
              linkedAlerts.map((alert) => (
                <button
                  className="related-record"
                  key={alert.id}
                  onClick={() => openDetail({ type: 'alert', id: alert.id })}
                >
                  <div>
                    <span className="mono muted text-xs">{alert.id}</span>
                    <strong>{alert.title}</strong>
                  </div>
                  <SeverityLabel severity={alert.severity} />
                </button>
              ))
            ) : (
              <p className="quiet-empty">No associated alerts.</p>
            )}
          </section>
          <section className="drawer-section">
            <div className="section-heading">
              <h3>Linked investigations</h3>
              <Button
                variant="ghost"
                onClick={() => {
                  closeDetail();
                  navigate(`/investigations?source=${source.id}`);
                }}
              >
                Create case <ArrowUpRight size={13} />
              </Button>
            </div>
            {linkedCases.length ? (
              linkedCases.map((item) => (
                <Link
                  className="related-record"
                  key={item.id}
                  to={`/investigations/${item.id}`}
                  onClick={closeDetail}
                >
                  <div>
                    <span className="mono muted text-xs">{item.id}</span>
                    <strong>{item.title}</strong>
                  </div>
                  <ExternalLink size={14} />
                </Link>
              ))
            ) : (
              <p className="quiet-empty">No linked investigations.</p>
            )}
          </section>
        </>
      );
    }
  } else if (detail.type === 'alert') {
    const alert = alerts.find((item) => item.id === detail.id);
    if (alert) {
      const source = sourceMap.get(alert.sourceId);
      const rule = ruleMap.get(alert.ruleId);
      title = alert.title;
      eyebrow = alert.id;
      content = (
        <>
          <div className="detail-tags">
            <SeverityLabel severity={alert.severity} />
            <span className={`state-tag ${alert.status}`}>{displayStatus(alert.status)}</span>
          </div>
          <p className="detail-description">{rule?.description}</p>
          <div className="local-state-notice">
            Local demo state · changes are saved in this browser only.
          </div>
          <div className="alert-management">
            <label>
              Status
              <select
                value={alert.status}
                onChange={(event) =>
                  updateAlert(alert.id, { status: event.target.value as typeof alert.status })
                }
              >
                {['open', 'acknowledged', 'investigating', 'resolved'].map((value) => (
                  <option key={value} value={value}>
                    {displayStatus(value)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Assigned analyst
              <select
                value={alert.analyst}
                onChange={(event) => updateAlert(alert.id, { analyst: event.target.value })}
              >
                {analysts.map((analyst) => (
                  <option key={analyst}>{analyst}</option>
                ))}
              </select>
            </label>
          </div>
          {alert.status === 'open' && (
            <Button
              variant="primary"
              onClick={() => updateAlert(alert.id, { status: 'acknowledged' })}
            >
              <ShieldCheck size={15} />
              Acknowledge alert
            </Button>
          )}
          <dl className="metadata-grid">
            <div>
              <dt>Source IP</dt>
              <dd>
                <button
                  className="text-link mono"
                  onClick={() => openDetail({ type: 'source', id: alert.sourceId })}
                >
                  {source?.ip}
                  <ArrowUpRight size={12} />
                </button>
              </dd>
            </div>
            <div>
              <dt>Created</dt>
              <dd>{dateTime(alert.createdAt, preferences.timezone, true)}</dd>
            </div>
            <div>
              <dt>Detection rule</dt>
              <dd>
                <button
                  className="text-link"
                  onClick={() => openDetail({ type: 'rule', id: alert.ruleId })}
                >
                  {rule?.name}
                </button>
              </dd>
            </div>
            <div>
              <dt>Linked events</dt>
              <dd>{alert.eventIds.length}</dd>
            </div>
          </dl>
          <section className="drawer-section">
            <h3>Recommended next step</h3>
            <p>{rule?.recommendation}</p>
          </section>
          <section className="drawer-section">
            <h3>Triggering events</h3>
            <EventFeed
              events={alert.eventIds
                .map((id) => eventMap.get(id))
                .filter((event): event is SecurityEvent => Boolean(event))}
            />
          </section>
          <section className="drawer-section">
            <h3>
              Analyst notes <span className="count-label">{alert.notes.length}</span>
            </h3>
            <NotesList notes={alert.notes} />
            <NoteComposer
              onAdd={(text) =>
                updateAlert(alert.id, {
                  notes: [
                    ...alert.notes,
                    {
                      id: `note-${Date.now()}-${alert.notes.length}`,
                      text,
                      author: preferences.name,
                      timestamp: new Date().toISOString(),
                    },
                  ],
                })
              }
            />
          </section>
        </>
      );
    }
  } else if (detail.type === 'rule') {
    const rule = ruleMap.get(detail.id);
    if (rule) {
      const matching = periodEvents.filter((event) => event.ruleId === rule.id);
      title = rule.name;
      eyebrow = rule.id;
      content = (
        <>
          <div className="detail-tags">
            <SeverityLabel severity={rule.severity} />
            <span className="state-tag enabled">Enabled · demo</span>
            <span className="muted">{rule.category}</span>
          </div>
          <p className="detail-description">{rule.description}</p>
          <div className="source-profile-stats">
            <div>
              <span>Triggers in period</span>
              <strong>{number(matching.length)}</strong>
            </div>
            <div>
              <span>Unique sources</span>
              <strong>{new Set(matching.map((event) => event.sourceId)).size}</strong>
            </div>
          </div>
          <section className="drawer-section">
            <h3>Demonstration logic</h3>
            <p>{rule.logic}</p>
            <p className="fine-print">
              This rule describes deterministic mock detections. No SIEM or live detection engine is
              running.
            </p>
          </section>
          <section className="drawer-section">
            <h3>Analyst guidance</h3>
            <p>{rule.recommendation}</p>
          </section>
          <section className="drawer-section">
            <div className="section-heading">
              <h3>Recent detections</h3>
              <Button
                variant="ghost"
                onClick={() => {
                  closeDetail();
                  navigate(`/alerts?rule=${rule.id}`);
                }}
              >
                View alerts <ArrowUpRight size={13} />
              </Button>
            </div>
            <EventFeed events={matching.slice(0, 6)} />
          </section>
        </>
      );
    }
  }
  return (
    <Drawer
      title={title || 'Record unavailable'}
      eyebrow={eyebrow}
      onClose={closeDetail}
      onBack={detailHistory.length > 1 ? backDetail : undefined}
    >
      {content || (
        <div className="empty-state">
          <Clock3 size={24} />
          <h3>Record unavailable</h3>
          <p>This record is not part of the current dataset.</p>
        </div>
      )}
    </Drawer>
  );
}
