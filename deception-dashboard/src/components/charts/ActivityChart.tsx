import { useState } from 'react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { useWorkspace } from '../../app/context';
import { activityBins } from '../../lib/selectors';
import { number } from '../../lib/format';
import type { SecurityEvent } from '../../types';

export function ActivityChart({ events }: { events: SecurityEvent[] }) {
  const { range, preferences, data } = useWorkspace();
  const [visible, setVisible] = useState({ mongodb: true, redis: true });
  const bins = activityBins(events, range, data.snapshotAt);
  const label = (value: string) =>
    new Intl.DateTimeFormat('en-GB', {
      timeZone: preferences.timezone,
      ...(range === '7d'
        ? { day: '2-digit', month: 'short' }
        : { hour: '2-digit', minute: '2-digit', hour12: false }),
    }).format(new Date(value));
  return (
    <>
      <div className="chart-topline">
        <div>
          <h2>Event activity</h2>
          <span className="section-description">Requests across your simulated services</span>
        </div>
        <div className="chart-legend">
          {(['mongodb', 'redis'] as const).map((service) => (
            <button
              key={service}
              aria-pressed={visible[service]}
              className={!visible[service] ? 'inactive' : ''}
              disabled={visible[service] && !visible[service === 'mongodb' ? 'redis' : 'mongodb']}
              onClick={() => setVisible((value) => ({ ...value, [service]: !value[service] }))}
            >
              <span className={`legend-swatch ${service}`} />
              {service === 'mongodb' ? 'MongoDB' : 'Redis'}
              <strong>{number(events.filter((event) => event.service === service).length)}</strong>
            </button>
          ))}
        </div>
      </div>
      <div
        className="activity-chart"
        role="img"
        aria-label={`Time series of ${number(events.length)} demonstration events. MongoDB ${events.filter((event) => event.service === 'mongodb').length}, Redis ${events.filter((event) => event.service === 'redis').length}.`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart
            data={bins}
            margin={{ top: 15, right: 8, left: -21, bottom: 2 }}
            accessibilityLayer
          >
            <CartesianGrid vertical={false} stroke="var(--border)" strokeDasharray="3 5" />
            <XAxis
              dataKey="timestamp"
              tickFormatter={label}
              axisLine={false}
              tickLine={false}
              minTickGap={46}
              tick={{ fill: 'var(--muted)', fontSize: 10 }}
              dy={10}
            />
            <YAxis
              axisLine={false}
              tickLine={false}
              allowDecimals={false}
              tick={{ fill: 'var(--muted)', fontSize: 10 }}
              tickCount={5}
            />
            <Tooltip
              cursor={{ stroke: 'var(--text-muted)', strokeDasharray: '3 3' }}
              content={({ active, payload, label: time }) =>
                active && payload.length ? (
                  <div className="chart-tooltip">
                    <span>
                      {label(String(time))} {preferences.timezone === 'UTC' ? 'UTC' : 'IST'}
                    </span>
                    {payload
                      .filter((item) => item.dataKey !== 'fill')
                      .map((item) => (
                        <div key={String(item.dataKey)}>
                          <i style={{ background: item.color }} />
                          {item.name}
                          <strong>{number(Number(item.value))}</strong>
                        </div>
                      ))}
                  </div>
                ) : null
              }
            />
            {visible.mongodb && (
              <Area
                type="monotone"
                dataKey="mongodb"
                name="MongoDB"
                stroke="#a3b8a0"
                fill="#a3b8a0"
                fillOpacity={0.07}
                strokeWidth={1.8}
                dot={false}
                activeDot={{ r: 3, strokeWidth: 2, stroke: 'var(--bg)' }}
                isAnimationActive={false}
              />
            )}
            {visible.redis && (
              <Line
                type="monotone"
                dataKey="redis"
                name="Redis"
                stroke="#77848b"
                strokeWidth={1.6}
                strokeDasharray="4 3"
                dot={false}
                activeDot={{ r: 3 }}
                isAnimationActive={false}
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </>
  );
}
