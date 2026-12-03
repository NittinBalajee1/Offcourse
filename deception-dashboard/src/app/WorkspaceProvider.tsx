import { useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { demoRepository } from '../data/repository';
import type { SecurityRepository, Snapshot } from '../data/repository';
import { usePersistentState } from '../hooks/usePersistentState';
import { defaultPreferences, validAlerts, validCases, validPreferences } from '../lib/storage';
import type { Alert, Detail, Investigation, TimeRange } from '../types';
import { WorkspaceContext } from './context';

export function WorkspaceProvider({
  children,
  repository = demoRepository,
}: {
  children: ReactNode;
  repository?: SecurityRepository;
}) {
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    repository
      .loadSnapshot()
      .then((value) => {
        if (active) setSnapshot(value);
      })
      .catch(() => {
        if (active)
          setError(
            'The workspace could not be loaded. Your saved local changes have not been deleted.',
          );
      });
    return () => {
      active = false;
    };
  }, [repository, attempt]);
  if (error)
    return (
      <main className="boot-state">
        <div className="brand-mark" />
        <h1>Workspace unavailable</h1>
        <p>{error}</p>
        <button
          className="button primary"
          onClick={() => {
            setError(null);
            setAttempt((value) => value + 1);
          }}
        >
          Try again
        </button>
      </main>
    );
  if (!snapshot)
    return (
      <main className="boot-state" role="status">
        <div className="brand-mark" />
        <p>Opening demo workspace…</p>
      </main>
    );
  return <LoadedWorkspace data={snapshot}>{children}</LoadedWorkspace>;
}
function LoadedWorkspace({ data, children }: { data: Snapshot; children: ReactNode }) {
  const alertState = usePersistentState('deception.alerts.v1', data.alerts, validAlerts);
  const caseState = usePersistentState('deception.cases.v1', data.investigations, validCases);
  const preferencesState = usePersistentState(
    'deception.preferences.v1',
    defaultPreferences,
    validPreferences,
  );
  const [range, setRange] = useState<TimeRange>('24h');
  const [detailHistory, setDetails] = useState<Detail[]>([]);
  const preferences = preferencesState.value;
  useEffect(() => {
    const query = matchMedia('(prefers-color-scheme: dark)');
    const apply = () => {
      document.documentElement.dataset.theme =
        preferences.theme === 'system' ? (query.matches ? 'dark' : 'light') : preferences.theme;
      document.documentElement.dataset.density = preferences.compact ? 'compact' : 'comfortable';
    };
    apply();
    query.addEventListener('change', apply);
    return () => query.removeEventListener('change', apply);
  }, [preferences.theme, preferences.compact]);
  const maps = useMemo(
    () => ({
      eventMap: new Map(data.events.map((item) => [item.id, item])),
      sourceMap: new Map(data.sources.map((item) => [item.id, item])),
      sessionMap: new Map(data.sessions.map((item) => [item.id, item])),
      ruleMap: new Map(data.rules.map((item) => [item.id, item])),
    }),
    [data],
  );
  const updateAlert = (id: string, patch: Partial<Alert>) =>
    alertState.update((items) =>
      items.map((item) =>
        item.id === id
          ? { ...item, ...patch, id: item.id, updatedAt: new Date().toISOString() }
          : item,
      ),
    );
  const updateCase = (id: string, patch: Partial<Investigation>) =>
    caseState.update((items) =>
      items.map((item) =>
        item.id === id
          ? { ...item, ...patch, id: item.id, updatedAt: new Date().toISOString() }
          : item,
      ),
    );
  const createCase = (
    item: Omit<Investigation, 'id' | 'createdAt' | 'updatedAt' | 'notes' | 'findings'>,
  ) => {
    const next =
      Math.max(40, ...caseState.value.map((entry) => Number(entry.id.split('-').at(-1)) || 0)) + 1;
    const created = {
      ...item,
      id: `INV-2026-${String(next).padStart(4, '0')}`,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      notes: [],
      findings: [],
    };
    caseState.update((items) => [created, ...items]);
    return created;
  };
  return (
    <WorkspaceContext.Provider
      value={{
        data,
        alerts: alertState.value,
        cases: caseState.value,
        preferences,
        range,
        setRange,
        detail: detailHistory.at(-1) || null,
        detailHistory,
        openDetail: (detail) => setDetails((items) => [...items, detail]),
        closeDetail: () => setDetails([]),
        backDetail: () => setDetails((items) => items.slice(0, -1)),
        updateAlert,
        updateCase,
        createCase,
        updatePreferences: preferencesState.update,
        resetLocalState: () => {
          alertState.update(data.alerts);
          caseState.update(data.investigations);
          preferencesState.update(defaultPreferences);
        },
        storageError: alertState.error || caseState.error || preferencesState.error,
        ...maps,
      }}
    >
      {children}
    </WorkspaceContext.Provider>
  );
}
