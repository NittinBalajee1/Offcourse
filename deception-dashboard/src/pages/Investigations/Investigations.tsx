import {
  ArrowLeft,
  ArrowUpRight,
  ChevronRight,
  Download,
  FileText,
  Plus,
  ShieldCheck,
} from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { analysts } from '../../data/mock';
import { dateTime, displayStatus, download, initials, severityOrder } from '../../lib/format';
import {
  Button,
  EmptyState,
  FilterSelect,
  NoteComposer,
  PageHeading,
  SearchField,
  SeverityLabel,
} from '../../components/ui/Primitives';
import { Modal } from '../../components/ui/Drawer';
import { DataTable } from '../../components/tables/DataTable';
import type { Column } from '../../components/tables/DataTable';
import { NotesList } from '../../components/layout/GlobalDetails';
import { EventFeed } from '../../components/ui/EventFeed';
import type { Investigation, SecurityEvent, Severity } from '../../types';

function CreateCase({ onClose, sourceId }: { onClose: () => void; sourceId?: string }) {
  const { data, createCase, sourceMap } = useWorkspace();
  const navigate = useNavigate();
  const [title, setTitle] = useState('');
  const [summary, setSummary] = useState('');
  const [severity, setSeverity] = useState<Severity>('medium');
  const [analyst, setAnalyst] = useState('Alex Morgan');
  const [source, setSource] = useState(sourceId && sourceMap.has(sourceId) ? sourceId : '');
  return (
    <Modal title="Create demonstration case" onClose={onClose}>
      <p className="muted">
        Organize observations and fictional evidence. This case is saved only in your browser.
      </p>
      <form
        className="case-form"
        onSubmit={(event) => {
          event.preventDefault();
          if (!title.trim() || summary.trim().length < 10) return;
          const item = createCase({
            title: title.trim(),
            summary: summary.trim(),
            severity,
            status: 'open',
            analyst,
            sourceIds: source ? [source] : [],
            eventIds: source
              ? data.events
                  .filter((item) => item.sourceId === source)
                  .slice(0, 6)
                  .map((item) => item.id)
              : [],
            alertIds: [],
          });
          onClose();
          navigate(`/investigations/${item.id}`);
        }}
      >
        <label>
          Case title
          <input
            autoFocus
            required
            value={title}
            maxLength={120}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Describe what you’re investigating"
          />
        </label>
        <label>
          Summary
          <textarea
            required
            minLength={10}
            maxLength={2000}
            value={summary}
            onChange={(event) => setSummary(event.target.value)}
            rows={3}
            placeholder="Add context, scope, and the question to answer…"
          />
          <span className="field-hint">At least 10 characters. Synthetic data only.</span>
        </label>
        <div className="form-grid">
          <label>
            Severity
            <select
              value={severity}
              onChange={(event) => setSeverity(event.target.value as Severity)}
            >
              {['critical', 'high', 'medium', 'low', 'info'].map((value) => (
                <option key={value} value={value}>
                  {value[0].toUpperCase() + value.slice(1)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Assigned analyst
            <select value={analyst} onChange={(event) => setAnalyst(event.target.value)}>
              {analysts.map((name) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </label>
        </div>
        <label>
          Link a fictional source
          <select value={source} onChange={(event) => setSource(event.target.value)}>
            <option value="">No source selected</option>
            {data.sources.map((item) => (
              <option value={item.id} key={item.id}>
                {item.ip} · {item.country}
              </option>
            ))}
          </select>
        </label>
        <div className="dialog-actions">
          <Button onClick={onClose}>Cancel</Button>
          <Button
            type="submit"
            variant="primary"
            disabled={!title.trim() || summary.trim().length < 10}
          >
            Create case
          </Button>
        </div>
      </form>
    </Modal>
  );
}
export default function Investigations() {
  const { cases, preferences } = useWorkspace();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [creating, setCreating] = useState(Boolean(params.get('source')));
  const filtered = cases.filter(
    (item) =>
      (status === 'all' || item.status === status) &&
      `${item.id} ${item.title} ${item.analyst}`.toLowerCase().includes(query.toLowerCase()),
  );
  const columns: Column<Investigation>[] = [
    {
      key: 'case',
      label: 'Case',
      render: (item) => (
        <div className="primary-cell">
          <strong>{item.title}</strong>
          <span className="mono">{item.id}</span>
        </div>
      ),
      sortValue: (item) => item.title,
    },
    {
      key: 'severity',
      label: 'Severity',
      render: (item) => <SeverityLabel severity={item.severity} />,
      sortValue: (item) => severityOrder[item.severity],
    },
    {
      key: 'status',
      label: 'Status',
      render: (item) => (
        <span className={`state-tag ${item.status}`}>{displayStatus(item.status)}</span>
      ),
      sortValue: (item) => item.status,
    },
    {
      key: 'analyst',
      label: 'Assigned analyst',
      render: (item) => (
        <span className="analyst-cell">
          <span className="mini-avatar">{initials(item.analyst)}</span>
          {item.analyst}
        </span>
      ),
      sortValue: (item) => item.analyst,
    },
    {
      key: 'evidence',
      label: 'Evidence',
      render: (item) => <span className="muted">{item.eventIds.length} events</span>,
      sortValue: (item) => item.eventIds.length,
    },
    {
      key: 'updated',
      label: 'Last updated',
      render: (item) => (
        <span className="timestamp">{dateTime(item.updatedAt, preferences.timezone, true)}</span>
      ),
      sortValue: (item) => item.updatedAt,
    },
    {
      key: 'arrow',
      label: '',
      render: () => <ChevronRight className="row-chevron" size={14} />,
      className: 'action-column',
    },
  ];
  const close = () => {
    setCreating(false);
    setParams({}, { replace: true });
  };
  return (
    <div className="page">
      <PageHeading
        title="Investigations"
        subtitle="Turn observations into a clear, documented case"
      >
        <Button variant="primary" onClick={() => setCreating(true)}>
          <Plus size={15} />
          Create case
        </Button>
      </PageHeading>
      <div className="case-summary">
        <span>
          <FolderMark />
          <strong>{cases.filter((item) => item.status !== 'closed').length}</strong> active cases
        </span>
        <span>
          <strong>{cases.filter((item) => item.status === 'in_progress').length}</strong> in
          progress
        </span>
        <span className="muted">A passive workspace. No external systems are contacted.</span>
      </div>
      <div className="explorer-toolbar">
        <SearchField
          value={query}
          onChange={setQuery}
          placeholder="Search cases, titles, analysts…"
          label="Search investigations"
        />
        <FilterSelect
          label="Case status"
          value={status}
          onChange={setStatus}
          options={[
            { value: 'all', label: 'All statuses' },
            ...['open', 'in_progress', 'closed'].map((value) => ({
              value,
              label: displayStatus(value),
            })),
          ]}
        />
      </div>
      <DataTable
        rows={filtered}
        columns={columns}
        getId={(item) => item.id}
        onRow={(item) => navigate(`/investigations/${item.id}`)}
        pageSize={preferences.pageSize}
        label="investigations"
        onReset={() => {
          setQuery('');
          setStatus('all');
        }}
        defaultSort={{ key: 'updated', direction: 'desc' }}
      />
      {creating && <CreateCase onClose={close} sourceId={params.get('source') || undefined} />}
    </div>
  );
}
function FolderMark() {
  return <FileText size={15} />;
}
export function InvestigationDetail() {
  const { id } = useParams();
  const { cases, updateCase, eventMap, sourceMap, preferences, openDetail } = useWorkspace();
  const item = cases.find((entry) => entry.id === id);
  if (!item)
    return (
      <div className="page">
        <EmptyState
          title="Case not found"
          description="This case is not in your local demo workspace."
        />
        <Link className="button" to="/investigations">
          Back to investigations
        </Link>
      </div>
    );
  const linkedEvents = item.eventIds
    .map((eventId) => eventMap.get(eventId))
    .filter((event): event is SecurityEvent => Boolean(event));
  const timeline = [
    {
      id: 'created',
      timestamp: item.createdAt,
      title: 'Case created',
      description: `Assigned to ${item.analyst}`,
    },
    ...linkedEvents
      .slice(0, 3)
      .map((event) => ({
        id: event.id,
        timestamp: event.timestamp,
        title: `${event.operation} recorded`,
        description: `${sourceMap.get(event.sourceId)?.ip} · ${event.service}`,
      })),
    ...item.notes.map((note) => ({
      id: note.id,
      timestamp: note.timestamp,
      title: `${note.author} added a note`,
      description: note.text,
    })),
  ].sort((a, b) => a.timestamp.localeCompare(b.timestamp));
  return (
    <div className="page case-detail">
      <Link className="back-link" to="/investigations">
        <ArrowLeft size={14} />
        Investigations<span>/</span>
        <code>{item.id}</code>
      </Link>
      <PageHeading title={item.title} subtitle="Local demonstration investigation">
        <Button
          onClick={() =>
            download(
              `${item.id}-evidence.json`,
              JSON.stringify(
                {
                  investigation: item,
                  events: linkedEvents,
                  sources: item.sourceIds.map((source) => sourceMap.get(source)),
                  dataOrigin: 'fictional_demo',
                },
                null,
                2,
              ),
            )
          }
        >
          <Download size={14} />
          Export evidence
        </Button>
      </PageHeading>
      <div className="case-metadata">
        <SeverityLabel severity={item.severity} />
        <label>
          <span className="sr-only">Case status</span>
          <select
            value={item.status}
            onChange={(event) =>
              updateCase(item.id, { status: event.target.value as Investigation['status'] })
            }
          >
            {['open', 'in_progress', 'closed'].map((value) => (
              <option key={value} value={value}>
                {displayStatus(value)}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span className="sr-only">Case analyst</span>
          <select
            value={item.analyst}
            onChange={(event) => updateCase(item.id, { analyst: event.target.value })}
          >
            {analysts.map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>
        <span className="muted text-xs">
          Updated {dateTime(item.updatedAt, preferences.timezone, true)}
        </span>
      </div>
      <div className="case-detail-grid">
        <div>
          <section className="case-section">
            <h2>Case summary</h2>
            <p>{item.summary}</p>
          </section>
          <section className="case-section">
            <h2>Activity timeline</h2>
            <ol className="case-timeline">
              {timeline.map((entry) => (
                <li key={entry.id}>
                  <span className="timeline-dot" />
                  <time dateTime={entry.timestamp}>
                    {dateTime(entry.timestamp, preferences.timezone, true)}
                  </time>
                  <strong>{entry.title}</strong>
                  <p>{entry.description}</p>
                </li>
              ))}
            </ol>
          </section>
          <section className="case-section">
            <h2>Analyst notes</h2>
            <NotesList notes={item.notes} />
            <NoteComposer
              onAdd={(text) =>
                updateCase(item.id, {
                  notes: [
                    ...item.notes,
                    {
                      id: `case-note-${Date.now()}-${item.notes.length}`,
                      text,
                      author: preferences.name,
                      timestamp: new Date().toISOString(),
                    },
                  ],
                })
              }
            />
          </section>
        </div>
        <aside>
          <section className="case-section">
            <div className="section-heading">
              <h2>Evidence</h2>
              <span className="count-label">{item.eventIds.length} records</span>
            </div>
            {linkedEvents.length ? (
              <EventFeed events={linkedEvents} />
            ) : (
              <p className="quiet-empty">No events linked yet.</p>
            )}
          </section>
          <section className="case-section">
            <h2>Source addresses</h2>
            {item.sourceIds.length ? (
              item.sourceIds.map((sourceId) => {
                const source = sourceMap.get(sourceId);
                return source ? (
                  <button
                    className="related-record"
                    key={source.id}
                    onClick={() => openDetail({ type: 'source', id: source.id })}
                  >
                    <div>
                      <strong className="mono">{source.ip}</strong>
                      <span>
                        {source.country} · AS{source.asn}
                      </span>
                    </div>
                    <ArrowUpRight size={15} />
                  </button>
                ) : null;
              })
            ) : (
              <p className="quiet-empty">No source linked to this case.</p>
            )}
            <p className="fine-print">
              These addresses and location labels are fictional. An IP address does not identify an
              individual.
            </p>
          </section>
          <section className="case-section">
            <h2>Findings</h2>
            {item.findings.length ? (
              item.findings.map((finding) => (
                <p className="finding" key={finding}>
                  <ShieldCheck size={15} />
                  {finding}
                </p>
              ))
            ) : (
              <p className="quiet-empty">
                No findings recorded. Use notes to document your observations.
              </p>
            )}
          </section>
        </aside>
      </div>
    </div>
  );
}
