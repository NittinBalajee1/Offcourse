import { ChevronRight, MapPin } from 'lucide-react';
import { useState } from 'react';
import { useWorkspace } from '../../app/context';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { dateTime, number } from '../../lib/format';
import {
  Button,
  FilterSelect,
  PageHeading,
  RangeSelector,
  SearchField,
  ServiceLabel,
} from '../../components/ui/Primitives';
import { DataTable } from '../../components/tables/DataTable';
import type { Column } from '../../components/tables/DataTable';
import type { Source } from '../../types';

export default function SourceIntelligence() {
  const { data, cases, preferences, openDetail } = useWorkspace();
  const { events } = useRangeEvents();
  const [query, setQuery] = useState('');
  const [country, setCountry] = useState('all');
  const countries = [...new Set(data.sources.map((source) => source.country))].sort();
  const rows = data.sources
    .map((source) => {
      const all = data.events.filter((event) => event.sourceId === source.id);
      const current = events.filter((event) => event.sourceId === source.id);
      return {
        ...source,
        count: current.length,
        firstSeen: all.at(-1)?.timestamp || data.snapshotAt,
        lastSeen: all[0]?.timestamp || data.snapshotAt,
        services: [...new Set(current.map((event) => event.service))],
        cases: cases.filter((item) => item.sourceIds.includes(source.id)).length,
      };
    })
    .filter(
      (source) =>
        source.count > 0 &&
        (country === 'all' || source.country === country) &&
        `${source.ip} ${source.country} ${source.asn} ${source.organization}`
          .toLowerCase()
          .includes(query.toLowerCase()),
    );
  type Row = (typeof rows)[number];
  const columns: Column<Row>[] = [
    {
      key: 'ip',
      label: 'Source IP',
      render: (source) => <span className="ip-address">{source.ip}</span>,
      sortValue: (source) => source.ip,
    },
    {
      key: 'country',
      label: 'Country',
      render: (source) => (
        <span className="country-cell">
          <span>{source.countryCode}</span>
          {source.country}
        </span>
      ),
      sortValue: (source) => source.country,
    },
    {
      key: 'network',
      label: 'Network',
      render: (source) => (
        <div className="primary-cell">
          <span className="mono">AS{source.asn}</span>
          <span>{source.organization}</span>
        </div>
      ),
      sortValue: (source) => source.organization,
    },
    {
      key: 'first',
      label: 'First seen',
      render: (source) => (
        <span className="timestamp">{dateTime(source.firstSeen, preferences.timezone, true)}</span>
      ),
      sortValue: (source) => source.firstSeen,
    },
    {
      key: 'last',
      label: 'Last seen',
      render: (source) => (
        <span className="timestamp">{dateTime(source.lastSeen, preferences.timezone, true)}</span>
      ),
      sortValue: (source) => source.lastSeen,
    },
    {
      key: 'count',
      label: 'Events',
      render: (source) => <strong className="tabular">{number(source.count)}</strong>,
      sortValue: (source) => source.count,
    },
    {
      key: 'services',
      label: 'Services',
      render: (source) => (
        <span className="inline-services">
          {source.services.map((service) => (
            <ServiceLabel key={service} service={service} />
          ))}
        </span>
      ),
    },
    {
      key: 'cases',
      label: 'Cases',
      render: (source) => <span className="count-pill">{source.cases || '—'}</span>,
      sortValue: (source) => source.cases,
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
      <PageHeading
        title="Source Intelligence"
        subtitle="Context for the addresses in your demonstration dataset"
      >
        <RangeSelector />
      </PageHeading>
      <div className="geolocation-notice">
        <MapPin size={16} />
        <p>
          IP geolocation is approximate and does not identify an individual. All addresses are
          documentation-reserved; locations, organizations, and ASNs are fictional.
        </p>
      </div>
      <div className="explorer-toolbar">
        <SearchField
          value={query}
          onChange={setQuery}
          placeholder="Search IP, country, ASN, organization…"
          label="Search sources"
        />
        <FilterSelect
          label="Country"
          value={country}
          onChange={setCountry}
          options={[
            { value: 'all', label: 'All countries' },
            ...countries.map((value) => ({ value, label: value })),
          ]}
        />
      </div>
      <div className="result-summary">
        <span>
          {rows.length} sources{' '}
          <span className="muted">
            · {number(rows.reduce((total, source) => total + source.count, 0))} events in period
          </span>
        </span>
        {(query || country !== 'all') && (
          <Button
            variant="ghost"
            onClick={() => {
              setQuery('');
              setCountry('all');
            }}
          >
            Clear filters
          </Button>
        )}
      </div>
      <DataTable
        rows={rows}
        columns={columns}
        getId={(source: Source) => source.id}
        onRow={(source) => openDetail({ type: 'source', id: source.id })}
        pageSize={preferences.pageSize}
        label="sources"
        onReset={() => {
          setQuery('');
          setCountry('all');
        }}
        defaultSort={{ key: 'count', direction: 'desc' }}
      />
    </div>
  );
}
