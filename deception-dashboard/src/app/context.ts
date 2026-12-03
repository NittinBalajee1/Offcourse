import { createContext, useContext } from 'react';
import type { Snapshot } from '../data/repository';
import type {
  Alert,
  Detail,
  Investigation,
  Preferences,
  SecurityEvent,
  Source,
  Session,
  DetectionRule,
  TimeRange,
} from '../types';

export interface Workspace {
  data: Snapshot;
  alerts: Alert[];
  cases: Investigation[];
  preferences: Preferences;
  range: TimeRange;
  setRange: (range: TimeRange) => void;
  detail: Detail | null;
  detailHistory: Detail[];
  openDetail: (detail: Detail) => void;
  closeDetail: () => void;
  backDetail: () => void;
  updateAlert: (id: string, patch: Partial<Alert>) => void;
  updateCase: (id: string, patch: Partial<Investigation>) => void;
  createCase: (
    item: Omit<Investigation, 'id' | 'createdAt' | 'updatedAt' | 'notes' | 'findings'>,
  ) => Investigation;
  updatePreferences: (next: Preferences) => void;
  resetLocalState: () => void;
  storageError: string | null;
  eventMap: Map<string, SecurityEvent>;
  sourceMap: Map<string, Source>;
  sessionMap: Map<string, Session>;
  ruleMap: Map<string, DetectionRule>;
}
export const WorkspaceContext = createContext<Workspace | null>(null);
export function useWorkspace() {
  const context = useContext(WorkspaceContext);
  if (!context) throw new Error('Workspace provider is missing');
  return context;
}
