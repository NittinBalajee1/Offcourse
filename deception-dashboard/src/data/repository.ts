import {
  DEMO_NOW,
  events,
  sources,
  sessions,
  services,
  rules,
  initialAlerts,
  initialInvestigations,
} from './mock';
import type {
  Alert,
  DetectionRule,
  Investigation,
  SecurityEvent,
  Service,
  Session,
  Source,
} from '../types';

export interface Snapshot {
  snapshotAt: string;
  events: SecurityEvent[];
  sources: Source[];
  sessions: Session[];
  services: Service[];
  rules: DetectionRule[];
  alerts: Alert[];
  investigations: Investigation[];
}
export interface SecurityRepository {
  loadSnapshot(): Promise<Snapshot>;
}
/** Replace this adapter with API calls; presentation components consume typed props/context. */
export const demoRepository: SecurityRepository = {
  async loadSnapshot() {
    return {
      snapshotAt: DEMO_NOW.toISOString(),
      events,
      sources,
      sessions,
      services,
      rules,
      alerts: initialAlerts,
      investigations: initialInvestigations,
    };
  },
};
