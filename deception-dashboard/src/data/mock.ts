import type {
  Alert,
  DetectionRule,
  Investigation,
  SecurityEvent,
  Service,
  Session,
  Source,
} from '../types';

/** All timestamps, addresses, identities and network intelligence are fictional. */
export const DEMO_NOW = new Date('2026-11-12T14:30:00.000Z');
export const DAY = 86_400_000;
export const analysts = ['Unassigned', 'Alex Morgan', 'Jordan Lee', 'Priya Nair'];
export const services: Service[] = [
  {
    id: 'mongodb',
    name: 'MongoDB simulator',
    protocol: 'MongoDB wire protocol',
    port: 27017,
    version: 'Wire profile 17',
  },
  { id: 'redis', name: 'Redis simulator', protocol: 'RESP2', port: 6379, version: 'RESP2 profile' },
];
export const sources: Source[] = [
  {
    id: 'src-01',
    ip: '203.0.113.42',
    country: 'Germany',
    countryCode: 'DE',
    city: 'Frankfurt',
    lat: 50.11,
    lng: 8.68,
    asn: 64496,
    organization: 'Example Transit Network',
    risk: 'high',
  },
  {
    id: 'src-02',
    ip: '198.51.100.18',
    country: 'United States',
    countryCode: 'US',
    city: 'Ashburn',
    lat: 39.04,
    lng: -77.49,
    asn: 64497,
    organization: 'Documentation Cloud',
    risk: 'medium',
  },
  {
    id: 'src-03',
    ip: '192.0.2.84',
    country: 'Singapore',
    countryCode: 'SG',
    city: 'Singapore',
    lat: 1.35,
    lng: 103.82,
    asn: 64498,
    organization: 'Example Edge Services',
    risk: 'low',
  },
  {
    id: 'src-04',
    ip: '203.0.113.107',
    country: 'Netherlands',
    countryCode: 'NL',
    city: 'Amsterdam',
    lat: 52.37,
    lng: 4.9,
    asn: 64499,
    organization: 'Fictional Hosting Group',
    risk: 'critical',
  },
  {
    id: 'src-05',
    ip: '198.51.100.62',
    country: 'India',
    countryCode: 'IN',
    city: 'Chennai',
    lat: 13.08,
    lng: 80.27,
    asn: 64500,
    organization: 'Example Research Network',
    risk: 'low',
  },
  {
    id: 'src-06',
    ip: '192.0.2.146',
    country: 'Brazil',
    countryCode: 'BR',
    city: 'São Paulo',
    lat: -23.55,
    lng: -46.63,
    asn: 64501,
    organization: 'Documentation Networks',
    risk: 'high',
  },
  {
    id: 'src-07',
    ip: '203.0.113.211',
    country: 'United Kingdom',
    countryCode: 'GB',
    city: 'London',
    lat: 51.51,
    lng: -0.13,
    asn: 64502,
    organization: 'Example Compute',
    risk: 'medium',
  },
  {
    id: 'src-08',
    ip: '198.51.100.93',
    country: 'Japan',
    countryCode: 'JP',
    city: 'Tokyo',
    lat: 35.68,
    lng: 139.69,
    asn: 64503,
    organization: 'Fictional Infrastructure',
    risk: 'low',
  },
  {
    id: 'src-09',
    ip: '192.0.2.31',
    country: 'Australia',
    countryCode: 'AU',
    city: 'Sydney',
    lat: -33.87,
    lng: 151.21,
    asn: 64504,
    organization: 'Example Pacific Network',
    risk: 'info',
  },
  {
    id: 'src-10',
    ip: '203.0.113.76',
    country: 'United States',
    countryCode: 'US',
    city: 'Chicago',
    lat: 41.88,
    lng: -87.63,
    asn: 64505,
    organization: 'Documentation Transit',
    risk: 'medium',
  },
  {
    id: 'src-11',
    ip: '198.51.100.154',
    country: 'Germany',
    countryCode: 'DE',
    city: 'Berlin',
    lat: 52.52,
    lng: 13.41,
    asn: 64506,
    organization: 'Example Systems',
    risk: 'high',
  },
  {
    id: 'src-12',
    ip: '192.0.2.208',
    country: 'India',
    countryCode: 'IN',
    city: 'Mumbai',
    lat: 19.08,
    lng: 72.88,
    asn: 64507,
    organization: 'Fictional Lab Network',
    risk: 'info',
  },
];
export const rules: DetectionRule[] = [
  {
    id: 'rule-01',
    name: 'Database enumeration',
    category: 'Discovery',
    severity: 'high',
    description:
      'Repeated requests to enumerate databases from a demonstration source marked for review.',
    logic: 'MongoDB listDatabases from a source with elevated mock risk.',
    enabled: true,
    recommendation:
      'Review the associated session and compare enumeration with subsequent queries.',
  },
  {
    id: 'rule-02',
    name: 'Keyspace reconnaissance',
    category: 'Discovery',
    severity: 'medium',
    description: 'A Redis session requests a broad scan of the synthetic keyspace.',
    logic: 'Redis SCAN observed on the simulator.',
    enabled: true,
    recommendation: 'Inspect the requested namespace and related GET operations.',
  },
  {
    id: 'rule-03',
    name: 'Repeated authentication failures',
    category: 'Authentication',
    severity: 'critical',
    description: 'A fictional session repeatedly supplies invalid database credentials.',
    logic: 'Failed AUTH or authenticate operation in the seeded event stream.',
    enabled: true,
    recommendation:
      'Correlate failed authentication with other events from this documentation-range address.',
  },
  {
    id: 'rule-04',
    name: 'Unsupported command attempt',
    category: 'Command misuse',
    severity: 'high',
    description:
      'A session requests a command outside the simulator’s supported operation set. No supplied code is executed.',
    logic: 'Redis EVAL or an elevated MongoDB aggregate request is blocked.',
    enabled: true,
    recommendation:
      'Retain the raw command as evidence. Confirm the simulator recorded a blocked result.',
  },
  {
    id: 'rule-05',
    name: 'Cross-service discovery pattern',
    category: 'Correlation',
    severity: 'low',
    description: 'The same fictional source is associated with MongoDB and Redis sessions.',
    logic: 'A documentation-range source has events linked to both services.',
    enabled: true,
    recommendation:
      'Compare linked sessions before attributing a shared identity to a source address.',
  },
  {
    id: 'rule-06',
    name: 'Elevated request frequency',
    category: 'Behavior',
    severity: 'medium',
    description: 'A seeded request burst crosses a demonstration threshold.',
    logic: 'Synthetic burst marker in the fixed dataset; not a running detection engine.',
    enabled: true,
    recommendation: 'Review the event sequence and its case context.',
  },
];

let seed = 20261112;
function seeded() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
}
const dailyTotals = [1284, 1097, 868, 1415, 1230, 997, 1134];
// Fixed hourly density models bursts and quiet periods; chart counts come from events.
const hourlyDensity = [
  46, 38, 55, 70, 67, 82, 91, 75, 62, 54, 45, 58, 73, 90, 81, 61, 52, 42, 58, 72, 46, 36, 51, 42,
];
const generated: SecurityEvent[] = [];
for (let day = 0; day < dailyTotals.length; day++) {
  const total = dailyTotals[day];
  for (let index = 0; index < total; index++) {
    const sessionNumber = index % 48;
    const source = sources[(Math.floor(sessionNumber / 2) + day) % sources.length];
    const service = sessionNumber % 3 === 0 ? 'redis' : 'mongodb';
    const operations =
      service === 'mongodb'
        ? ['find', 'find', 'hello', 'listCollections', 'find', 'listDatabases', 'aggregate']
        : ['GET', 'GET', 'PING', 'SET', 'EXISTS', 'SCAN'];
    let operation = operations[Math.floor(seeded() * operations.length)];
    let ruleId: string | undefined;
    if (index % 113 === 0) {
      operation = service === 'redis' ? 'AUTH' : 'authenticate';
      ruleId = 'rule-03';
    } else if (service === 'redis' && index % 97 === 0) {
      operation = 'EVAL';
      ruleId = 'rule-04';
    } else if (operation === 'listDatabases' && ['high', 'critical'].includes(source.risk))
      ruleId = 'rule-01';
    else if (operation === 'SCAN') ruleId = 'rule-02';
    else if (operation === 'aggregate' && ['high', 'critical'].includes(source.risk))
      ruleId = 'rule-04';
    else if (index % 89 === 0) ruleId = 'rule-06';
    else if (index % 197 === 0) ruleId = 'rule-05';
    const rule = rules.find((item) => item.id === ruleId);
    const severity = rule?.severity || (index % 11 === 0 ? 'low' : 'info');
    const weights = hourlyDensity.map((_, hour) => hourlyDensity[(hour + day * 2) % 24]);
    let position = ((index + 0.25) / total) * weights.reduce((sum, value) => sum + value, 0);
    let hour = 0;
    while (hour < 23 && position >= weights[hour]) {
      position -= weights[hour];
      hour++;
    }
    const age = (hour + position / weights[hour]) * 3_600_000;
    const timestamp = new Date(
      DEMO_NOW.getTime() - day * DAY - Math.floor(age) - Math.floor(seeded() * 8000),
    ).toISOString();
    generated.push({
      id: `EVT-${String(generated.length + 1).padStart(6, '0')}`,
      timestamp,
      sourceId: source.id,
      service,
      operation,
      severity,
      status: ruleId === 'rule-03' || ruleId === 'rule-04' ? 'blocked' : 'observed',
      sessionId: `SES-${service === 'mongodb' ? 'MG' : 'RD'}-${day}${String(sessionNumber + 1).padStart(3, '0')}`,
      type:
        ruleId === 'rule-03'
          ? 'authentication'
          : ruleId === 'rule-04'
            ? 'detection'
            : ['listDatabases', 'listCollections', 'SCAN'].includes(operation)
              ? 'discovery'
              : 'query',
      ruleId,
    });
  }
}
export const events: SecurityEvent[] = generated.sort((a, b) =>
  b.timestamp.localeCompare(a.timestamp),
);
export const eventById = new Map(events.map((event) => [event.id, event]));
export const sourceById = new Map(sources.map((source) => [source.id, source]));
export const ruleById = new Map(rules.map((rule) => [rule.id, rule]));
const sessionMap = new Map<string, SecurityEvent[]>();
for (const event of events)
  sessionMap.set(event.sessionId, [...(sessionMap.get(event.sessionId) || []), event]);
export const sessions: Session[] = Array.from(sessionMap.entries()).map(([id, items]) => ({
  id,
  sourceId: items[0].sourceId,
  service: items[0].service,
  firstSeen: items[items.length - 1].timestamp,
  lastSeen: items[0].timestamp,
  eventIds: items.map((event) => event.id),
  active: DEMO_NOW.getTime() - Date.parse(items[0].timestamp) < 30 * 60_000,
}));
export const sessionById = new Map(sessions.map((session) => [session.id, session]));

export const initialAlerts: Alert[] = Array.from({ length: 8 }, (_, index) => {
  const rule = rules[index % rules.length];
  const matching = events.filter((event) => event.ruleId === rule.id);
  const event = matching[index * 2];
  const linked = events
    .filter((item) => item.sessionId === event.sessionId && item.ruleId === rule.id)
    .slice(0, 5);
  return {
    id: `ALT-${String(101 + index).padStart(4, '0')}`,
    title: rule.name,
    severity: rule.severity,
    status:
      index === 5
        ? 'resolved'
        : index === 2
          ? 'investigating'
          : index === 4
            ? 'acknowledged'
            : 'open',
    analyst: index === 0 || index === 3 ? 'Unassigned' : analysts[1 + (index % 3)],
    sourceId: event.sourceId,
    ruleId: rule.id,
    eventIds: linked.map((item) => item.id),
    createdAt: event.timestamp,
    updatedAt: event.timestamp,
    notes:
      index === 2
        ? [
            {
              id: 'note-seed-01',
              text: 'Authentication attempts were blocked. Reviewing the related discovery sequence in the synthetic session.',
              author: 'Priya Nair',
              timestamp: event.timestamp,
            },
          ]
        : [],
  };
});
export const initialInvestigations: Investigation[] = initialAlerts
  .slice(0, 3)
  .map((alert, index) => ({
    id: `INV-2026-00${41 + index}`,
    title: [
      'MongoDB enumeration sequence',
      'Redis keyspace reconnaissance',
      'Authentication failures across sessions',
    ][index],
    summary: [
      'Review repeated database discovery and subsequent queries from a fictional documentation-range source. Preserve related sessions and verify the blocked operations.',
      'Investigate the sequence of SCAN and GET requests against the synthetic Redis keyspace. This case contains demonstration records only.',
      'Correlate failed authentication with the discovery operations in linked fictional sessions. A source address alone does not identify a person.',
    ][index],
    severity: alert.severity,
    status: index === 2 ? 'closed' : index === 0 ? 'in_progress' : 'open',
    analyst: analysts[index + 1],
    sourceIds: [alert.sourceId],
    eventIds: events
      .filter((event) => event.sourceId === alert.sourceId)
      .slice(0, 6)
      .map((event) => event.id),
    alertIds: [alert.id],
    createdAt: alert.createdAt,
    updatedAt: alert.updatedAt,
    notes: [
      {
        id: `case-seed-${index}`,
        text: 'Initial evidence collected from the fixed demo snapshot. No external systems were contacted.',
        author: analysts[index + 1],
        timestamp: alert.createdAt,
      },
    ],
    findings:
      index === 2
        ? [
            'Invalid credentials were rejected in the synthetic event stream.',
            'The available IP metadata is fictional and cannot identify an individual.',
          ]
        : [],
  }));

export function rawEvent(event: SecurityEvent) {
  const source = sourceById.get(event.sourceId)!;
  const service = services.find((item) => item.id === event.service)!;
  return {
    event_id: event.id,
    timestamp: event.timestamp,
    data_origin: 'synthetic_demo',
    event_type: event.type,
    source: { ip: source.ip, source_id: source.id, geolocation: 'fictional_approximate' },
    destination: { service: event.service, address: '10.20.10.10', port: service.port },
    session_id: event.sessionId,
    operation: event.operation,
    severity: event.severity,
    result: event.status,
    payload:
      event.service === 'mongodb'
        ? {
            [event.operation]: ['hello', 'listDatabases', 'authenticate'].includes(event.operation)
              ? 1
              : 'records',
            $db: 'capstone',
          }
        : {
            command: event.operation,
            args:
              event.operation === 'PING'
                ? []
                : event.operation === 'SCAN'
                  ? ['0', 'MATCH', 'capstone:*']
                  : ['capstone:student:001'],
          },
    ...(event.ruleId
      ? { detection: { rule_id: event.ruleId, name: ruleById.get(event.ruleId)?.name } }
      : {}),
  };
}
