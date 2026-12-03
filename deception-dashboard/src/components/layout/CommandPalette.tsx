import { ArrowUpRight, Search } from 'lucide-react';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { navigation } from './navigation';
import { Modal } from '../ui/Drawer';

export function CommandPalette({ onClose }: { onClose: () => void }) {
  const { data, cases, openDetail, closeDetail, sourceMap } = useWorkspace();
  const [query, setQuery] = useState('');
  const [index, setIndex] = useState(0);
  const navigate = useNavigate();
  const q = query.toLowerCase().trim();
  const pages = navigation
    .flatMap((group) => group.items)
    .filter((item) => item.label.toLowerCase().includes(q))
    .map((item) => ({
      id: item.to,
      label: item.label,
      caption: 'Page',
      action: () => {
        closeDetail();
        navigate(item.to);
        onClose();
      },
    }));
  const sourceResults = q
    ? data.sources
        .filter((source) =>
          `${source.ip} ${source.country} ${source.organization}`.toLowerCase().includes(q),
        )
        .slice(0, 4)
        .map((source) => ({
          id: source.id,
          label: source.ip,
          caption: `Source · ${source.country}`,
          action: () => {
            openDetail({ type: 'source', id: source.id });
            onClose();
          },
        }))
    : [];
  const eventResults = q
    ? data.events
        .filter((event) =>
          `${event.id} ${event.operation} ${sourceMap.get(event.sourceId)?.ip}`
            .toLowerCase()
            .includes(q),
        )
        .slice(0, 4)
        .map((event) => ({
          id: event.id,
          label: `${event.operation} · ${event.id}`,
          caption: `Event · ${sourceMap.get(event.sourceId)?.ip}`,
          action: () => {
            openDetail({ type: 'event', id: event.id });
            onClose();
          },
        }))
    : [];
  const caseResults = q
    ? cases
        .filter((item) => `${item.id} ${item.title}`.toLowerCase().includes(q))
        .slice(0, 3)
        .map((item) => ({
          id: item.id,
          label: item.title,
          caption: item.id,
          action: () => {
            closeDetail();
            navigate(`/investigations/${item.id}`);
            onClose();
          },
        }))
    : [];
  const results = [...pages, ...sourceResults, ...caseResults, ...eventResults].slice(0, 10);
  const active = Math.min(index, Math.max(0, results.length - 1));
  return (
    <Modal title="Search workspace" onClose={onClose} className="command-palette">
      <div className="command-input">
        <Search size={18} />
        <input
          autoFocus
          role="combobox"
          aria-label="Search pages, sources, events and cases"
          aria-expanded="true"
          aria-controls="command-results"
          aria-activedescendant={results[active] ? `cmd-${active}` : undefined}
          placeholder="Search pages, sources, events…"
          value={query}
          onChange={(event) => {
            setQuery(event.target.value);
            setIndex(0);
          }}
          onKeyDown={(event) => {
            if (event.key === 'ArrowDown') {
              event.preventDefault();
              setIndex((active + 1) % Math.max(1, results.length));
            } else if (event.key === 'ArrowUp') {
              event.preventDefault();
              setIndex((active - 1 + results.length) % Math.max(1, results.length));
            } else if (event.key === 'Enter' && results[active]) {
              event.preventDefault();
              results[active].action();
            }
          }}
        />
      </div>
      <div
        className="command-results"
        id="command-results"
        role="listbox"
        aria-label="Search results"
      >
        {results.map((result, i) => (
          <button
            key={result.id}
            id={`cmd-${i}`}
            role="option"
            aria-selected={i === active}
            className={i === active ? 'selected' : ''}
            onMouseEnter={() => setIndex(i)}
            onClick={result.action}
          >
            <div>
              <strong>{result.label}</strong>
              <span>{result.caption}</span>
            </div>
            <ArrowUpRight size={14} />
          </button>
        ))}
        {!results.length && <p className="quiet-empty">No matching pages or records.</p>}
      </div>
      <div className="command-footer">
        <span>
          <kbd>↑</kbd>
          <kbd>↓</kbd> to navigate
        </span>
        <span>
          <kbd>Enter</kbd> to open
        </span>
        <span>
          <kbd>Esc</kbd> to close
        </span>
      </div>
    </Modal>
  );
}
