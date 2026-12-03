import { lazy, Suspense } from 'react';
import { Link, Route, Routes } from 'react-router-dom';
import { AppShell } from '../components/layout/AppShell';
import Overview from '../pages/Overview/Overview';
const LiveActivity = lazy(() => import('../pages/LiveActivity/LiveActivity'));
const Honeypots = lazy(() => import('../pages/Honeypots/Honeypots'));
const SIEM = lazy(() => import('../pages/SIEM/SIEM'));
const Alerts = lazy(() => import('../pages/Alerts/Alerts'));
const Investigations = lazy(() => import('../pages/Investigations/Investigations'));
const InvestigationDetail = lazy(() =>
  import('../pages/Investigations/Investigations').then((module) => ({
    default: module.InvestigationDetail,
  })),
);
const SourceIntelligence = lazy(() => import('../pages/SourceIntelligence/SourceIntelligence'));
const Settings = lazy(() => import('../pages/Settings/Settings'));
const GeographicActivity = lazy(() => import('../pages/GeographicActivity/GeographicActivity'));

export default function App() {
  return (
    <Suspense
      fallback={
        <div className="page loading-view" role="status">
          Opening workspace view�
        </div>
      }
    >
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<Overview />} />
          <Route path="activity" element={<LiveActivity />} />
          <Route path="honeypots" element={<Honeypots />} />
          <Route path="siem" element={<SIEM />} />
          <Route path="alerts" element={<Alerts />} />
          <Route path="investigations" element={<Investigations />} />
          <Route path="investigations/:id" element={<InvestigationDetail />} />
          <Route path="sources" element={<SourceIntelligence />} />
          <Route
            path="geography"
            element={
              <Suspense
                fallback={
                  <div className="page loading-view" role="status">
                    Opening geographic view…
                  </div>
                }
              >
                <GeographicActivity />
              </Suspense>
            }
          />
          <Route path="settings" element={<Settings />} />
          <Route
            path="*"
            element={
              <div className="page empty-state">
                <h1>Page not found</h1>
                <p>This page is not part of the demonstration workspace.</p>
                <Link className="button" to="/">
                  Back to overview
                </Link>
              </div>
            }
          />
        </Route>
      </Routes>
    </Suspense>
  );
}
