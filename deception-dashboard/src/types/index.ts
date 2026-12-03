export type ServiceId = 'mongodb' | 'redis';
export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info';
export type TimeRange = '1h' | '6h' | '24h' | '7d';
export type EventType = 'query' | 'discovery' | 'authentication' | 'detection';
export interface SecurityEvent {
  id: string;
  timestamp: string;
  sourceId: string;
  service: ServiceId;
  operation: string;
  severity: Severity;
  status: 'observed' | 'blocked';
  sessionId: string;
  type: EventType;
  ruleId?: string;
}
export interface Source {
  id: string;
  ip: string;
  country: string;
  countryCode: string;
  city: string;
  lat: number;
  lng: number;
  asn: number;
  organization: string;
  risk: Severity;
}
export interface Session {
  id: string;
  sourceId: string;
  service: ServiceId;
  firstSeen: string;
  lastSeen: string;
  eventIds: string[];
  active: boolean;
}
export interface Service {
  id: ServiceId;
  name: string;
  protocol: string;
  port: number;
  version: string;
}
export interface DetectionRule {
  id: string;
  name: string;
  category: string;
  severity: Severity;
  description: string;
  logic: string;
  enabled: boolean;
  recommendation: string;
}
export type AlertStatus = 'open' | 'acknowledged' | 'investigating' | 'resolved';
export interface AnalystNote {
  id: string;
  text: string;
  author: string;
  timestamp: string;
}
export interface Alert {
  id: string;
  title: string;
  severity: Severity;
  status: AlertStatus;
  analyst: string;
  sourceId: string;
  ruleId: string;
  eventIds: string[];
  createdAt: string;
  updatedAt: string;
  notes: AnalystNote[];
}
export type CaseStatus = 'open' | 'in_progress' | 'closed';
export interface Investigation {
  id: string;
  title: string;
  summary: string;
  severity: Severity;
  status: CaseStatus;
  analyst: string;
  sourceIds: string[];
  eventIds: string[];
  alertIds: string[];
  createdAt: string;
  updatedAt: string;
  notes: AnalystNote[];
  findings: string[];
}
export interface Preferences {
  name: string;
  email: string;
  theme: 'dark' | 'light' | 'system';
  timezone: 'UTC' | 'Asia/Kolkata';
  compact: boolean;
  pageSize: number;
  criticalNotifications: boolean;
  assignmentNotifications: boolean;
  digest: boolean;
}
export type Detail = { type: 'event' | 'source' | 'alert' | 'rule'; id: string };
