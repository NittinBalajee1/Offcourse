import { ArrowDown, ArrowUp, Check, Copy, Search, SearchX } from 'lucide-react';
import { useState } from 'react';
import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { useWorkspace } from '../../app/context';
import { rangeLabels } from '../../lib/selectors';
import type { Severity, TimeRange } from '../../types';

export function Button({
  children,
  className = '',
  variant = 'secondary',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: 'primary' | 'secondary' | 'ghost';
  children: ReactNode;
}) {
  return (
    <button type="button" {...props} className={`button ${variant} ${className}`}>
      {children}
    </button>
  );
}
export function IconButton({
  label,
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { label: string; children: ReactNode }) {
  return (
    <button
      type="button"
      {...props}
      className={`icon-button ${props.className || ''}`}
      aria-label={label}
      title={label}
    >
      {children}
    </button>
  );
}
export function SeverityLabel({ severity }: { severity: Severity }) {
  return (
    <span className={`severity ${severity}`}>
      <span />
      {severity}
    </span>
  );
}
export function StatusIndicator({
  label = 'Healthy',
  state = 'healthy',
}: {
  label?: string;
  state?: string;
}) {
  return (
    <span className={`status-indicator ${state}`}>
      <span />
      {label}
    </span>
  );
}
export function ServiceLabel({ service }: { service: string }) {
  return (
    <span className="service-label">
      <span className={`service-glyph ${service}`}>{service === 'mongodb' ? 'M' : 'R'}</span>
      {service === 'mongodb' ? 'MongoDB' : 'Redis'}
    </span>
  );
}
export function RangeSelector() {
  const { range, setRange } = useWorkspace();
  return (
    <label className="select-control range-select">
      <span className="sr-only">Time range</span>
      <select value={range} onChange={(event) => setRange(event.target.value as TimeRange)}>
        {Object.entries(rangeLabels).map(([value, label]) => (
          <option value={value} key={value}>
            {label}
          </option>
        ))}
      </select>
    </label>
  );
}
export function FilterSelect({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <label className="select-control">
      <span className="sr-only">{label}</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}
export function SearchField({
  value,
  onChange,
  placeholder = 'Search…',
  label = 'Search',
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  label?: string;
}) {
  return (
    <label className="search-field">
      <Search size={15} aria-hidden />
      <span className="sr-only">{label}</span>
      <input
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        type="search"
      />
    </label>
  );
}
export function EmptyState({
  title = 'No results found',
  description = 'Try a different search or adjust your filters.',
  onReset,
}: {
  title?: string;
  description?: string;
  onReset?: () => void;
}) {
  return (
    <div className="empty-state">
      <SearchX size={27} strokeWidth={1.3} />
      <h3>{title}</h3>
      <p>{description}</p>
      {onReset && <Button onClick={onReset}>Clear filters</Button>}
    </div>
  );
}
export function PageHeading({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children?: ReactNode;
}) {
  return (
    <div className="page-heading">
      <div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </div>
      <div className="page-heading-actions">{children}</div>
    </div>
  );
}
export function Metric({
  label,
  value,
  comparison,
  positive,
  detail,
}: {
  label: string;
  value: string;
  comparison?: string;
  positive?: boolean;
  detail?: string;
}) {
  return (
    <div className="metric">
      <span className="metric-label">{label}</span>
      <div className="metric-value">{value}</div>
      <div className="metric-context">
        {comparison && (
          <span className={positive ? 'metric-change' : 'metric-neutral'}>
            {positive !== undefined && (positive ? <ArrowUp size={11} /> : <ArrowDown size={11} />)}{' '}
            {comparison}
          </span>
        )}
        {detail && <span>{detail}</span>}
      </div>
    </div>
  );
}
export function CopyButton({ text, label = 'Copy JSON' }: { text: string; label?: string }) {
  const [status, setStatus] = useState<'idle' | 'copied' | 'failed'>('idle');
  async function copy() {
    try {
      await navigator.clipboard.writeText(text);
      setStatus('copied');
    } catch {
      setStatus('failed');
    }
  }
  return (
    <>
      <Button variant="ghost" className="copy-button" onClick={copy}>
        {status === 'copied' ? <Check size={14} /> : <Copy size={14} />}{' '}
        {status === 'copied' ? 'Copied' : label}
      </Button>
      {status === 'failed' && (
        <span className="inline-error" role="alert">
          Clipboard unavailable. Select and copy the text below.
        </span>
      )}
    </>
  );
}
export function NoteComposer({
  onAdd,
  label = 'Add an analyst note',
}: {
  onAdd: (text: string) => void;
  label?: string;
}) {
  const [text, setText] = useState('');
  return (
    <form
      className="note-composer"
      onSubmit={(event) => {
        event.preventDefault();
        if (text.trim()) {
          onAdd(text.trim());
          setText('');
        }
      }}
    >
      <label>
        <span className="sr-only">{label}</span>
        <textarea
          value={text}
          maxLength={1500}
          onChange={(event) => setText(event.target.value)}
          placeholder="Add context, an observation, or a next step…"
          rows={3}
        />
      </label>
      <div>
        <span className="muted text-xs">Saved in this browser only</span>
        <Button type="submit" variant="primary" disabled={!text.trim()}>
          Add note
        </Button>
      </div>
    </form>
  );
}
