import { ArrowUpRight, Globe2, MapPin } from 'lucide-react';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as L from 'leaflet';
import type { GeoJsonObject } from 'geojson';
import { useWorkspace } from '../../app/context';
import { useRangeEvents } from '../../hooks/useRangeEvents';
import { number } from '../../lib/format';
import {
  Button,
  EmptyState,
  FilterSelect,
  PageHeading,
  RangeSelector,
} from '../../components/ui/Primitives';

export default function GeographicActivity() {
  const { data, openDetail } = useWorkspace();
  const { events } = useRangeEvents();
  const [country, setCountry] = useState('all');
  const [selected, setSelected] = useState<string | null>(null);
  const [mapError, setMapError] = useState(false);
  const element = useRef<HTMLDivElement>(null);
  const mapRef = useRef<L.Map | null>(null);
  const markers = useRef<L.LayerGroup | null>(null);
  const countries = [...new Set(data.sources.map((source) => source.country))].sort();
  const rows = useMemo(
    () =>
      data.sources
        .map((source) => ({
          ...source,
          count: events.filter((event) => event.sourceId === source.id).length,
        }))
        .filter((source) => source.count > 0 && (country === 'all' || source.country === country)),
    [data.sources, events, country],
  );
  useEffect(() => {
    if (!element.current) return;
    const map = L.map(element.current, {
      scrollWheelZoom: false,
      minZoom: 1,
      maxZoom: 5,
      zoomSnap: 0.25,
      attributionControl: false,
      preferCanvas: true,
      maxBounds: [
        [-80, -180],
        [85, 180],
      ],
      maxBoundsViscosity: 0.8,
    }).setView([23, 15], 1.5);
    map.createPane('land');
    map.getPane('land')!.style.zIndex = '250';
    mapRef.current = map;
    markers.current = L.layerGroup().addTo(map);
    const controller = new AbortController();
    fetch(`${import.meta.env.BASE_URL}world.geojson`, { signal: controller.signal })
      .then((response) => {
        if (!response.ok) throw new Error('Basemap unavailable');
        return response.json();
      })
      .then((geometry: GeoJsonObject) => {
        L.geoJSON(geometry, {
          pane: 'land',
          interactive: false,
          style: { color: '#3b4345', weight: 0.65, fillColor: '#242b2d', fillOpacity: 1 },
        }).addTo(map);
      })
      .catch((error) => {
        if (error.name !== 'AbortError') setMapError(true);
      });
    const resize = new ResizeObserver(() => map.invalidateSize());
    resize.observe(element.current);
    return () => {
      controller.abort();
      resize.disconnect();
      map.remove();
      mapRef.current = null;
      markers.current = null;
    };
  }, []);
  useEffect(() => {
    const group = markers.current;
    if (!group) return;
    group.clearLayers();
    for (const source of rows) {
      const color = source.risk === 'high' || source.risk === 'critical' ? '#bf947e' : '#a3b8a0';
      const circle = L.circleMarker([source.lat, source.lng], {
        radius: Math.min(11, 4 + Math.sqrt(source.count) / 3),
        color: selected === source.id ? '#e8e9e6' : color,
        fillColor: color,
        fillOpacity: 0.8,
        weight: selected === source.id ? 2 : 1,
      }).addTo(group);
      const tooltip = document.createElement('span');
      tooltip.textContent = `${source.country} · ${source.ip} · ${source.count} events`;
      circle.bindTooltip(tooltip, { direction: 'top' });
      circle.on('click', () => setSelected(source.id));
    }
  }, [rows, selected]);
  const selectedSource = rows.find((source) => source.id === selected);
  return (
    <div className="page">
      <PageHeading
        title="Geographic Activity"
        subtitle="A geographic view of fictional source activity"
      >
        <FilterSelect
          label="Country"
          value={country}
          onChange={(value) => {
            setCountry(value);
            setSelected(null);
          }}
          options={[
            { value: 'all', label: 'All countries' },
            ...countries.map((value) => ({ value, label: value })),
          ]}
        />
        <RangeSelector />
      </PageHeading>
      <div className="geolocation-notice">
        <MapPin size={16} />
        <p>
          Locations are fictional, aggregated approximations. IP geolocation does not identify an
          individual. The basemap is bundled locally; no external tile requests are made.
        </p>
      </div>
      <div className="geographic-summary">
        <span>
          <strong>{number(rows.reduce((sum, source) => sum + source.count, 0))}</strong> events
        </span>
        <span>
          <strong>{rows.length}</strong> sources
        </span>
        <span>
          <strong>{new Set(rows.map((source) => source.country)).size}</strong> countries
        </span>
        <span className="map-offline-label">
          <Globe2 size={13} />
          Offline vector basemap
        </span>
      </div>
      <div className="geography-workspace">
        <section className="map-panel" aria-label="Approximate fictional source locations">
          <div className="map-canvas" ref={element} />
          <div className="map-attribution">Natural Earth · Fictional source locations</div>
          {mapError && (
            <div className="map-fallback" role="status">
              Basemap unavailable. Markers and the source list remain usable.
            </div>
          )}
          <div className="map-legend">
            <span>
              <i />
              Source location
            </span>
            <span>Marker size reflects event count</span>
          </div>
        </section>
        <aside className="geography-sources">
          <div className="section-heading">
            <h2>Sources</h2>
            <span className="count-label">{rows.length}</span>
          </div>
          <p className="fine-print">Select a point or use this keyboard-accessible list.</p>
          <div className="map-source-list">
            {rows.map((source) => (
              <button
                className={selected === source.id ? 'selected' : ''}
                key={source.id}
                onClick={() => {
                  setSelected(source.id);
                  mapRef.current?.setView([source.lat, source.lng], 3, { animate: false });
                }}
              >
                <span className="country-code">{source.countryCode}</span>
                <div>
                  <strong className="mono">{source.ip}</strong>
                  <span>
                    {source.city}, {source.country}
                  </span>
                </div>
                <strong className="tabular">{number(source.count)}</strong>
              </button>
            ))}
          </div>
          {!rows.length && (
            <EmptyState
              title="No sources"
              description="Try another country or time range."
              onReset={() => setCountry('all')}
            />
          )}{' '}
          {selectedSource && (
            <div className="selected-source">
              <span className="eyebrow">Selected source</span>
              <strong className="mono">{selectedSource.ip}</strong>
              <p>
                {selectedSource.organization} · AS{selectedSource.asn}
              </p>
              <Button onClick={() => openDetail({ type: 'source', id: selectedSource.id })}>
                View source profile <ArrowUpRight size={13} />
              </Button>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
