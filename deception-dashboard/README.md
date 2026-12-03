# Deception — Security Operations

A local React + TypeScript frontend for the Deception-as-a-Service university capstone. It presents synthetic MongoDB and Redis activity, detections, alerts, investigations, and fictional source intelligence. It does not connect to the VirtualBox lab, databases, cloud infrastructure, or external intelligence services.

## Run locally

Use Node.js 24 LTS and npm. From this directory:

```powershell
npm install
npm run dev
```

Open **http://127.0.0.1:5173/**. The server binds only to loopback. Stop it with Ctrl+C. No credentials, environment secrets, or cloud account are needed.

The existing computer has an older global Node. The project launcher can use the compatible Node bundled with the currently installed Codex runtime, without modifying global Node. If that runtime moves, install Node 24 or point `DECEPTION_NODE_PATH` at a compatible executable. Other computers should use Node 24 and the standard commands above. Installing dependencies with an older Node can produce engine warnings; the application checks and development server require a compatible runtime.

```powershell
npm run typecheck
npm run lint
npm run test
npm run build
npm run preview
```

`build` runs TypeScript checking before producing `dist/`. `preview` serves that output at **http://127.0.0.1:4173/**. For future static hosting, configure an SPA fallback to `index.html` so direct links to cases and other routes work.

## Explore the demonstration

- **Overview:** shared time ranges, derived metrics, MongoDB/Redis chart toggles, service status, and event inspection.
- **Live Activity:** search; service, severity, type, and operation filters; sorting; pagination; CSV export; event/session/source drawers; readable JSON and clipboard copying.
- **Honeypots:** protocol profiles, ports, connections, activity totals, and operation links into the explorer.
- **SIEM:** severity distribution, alert trends, deterministic rule matches, rule details, and recent detections.
- **Alerts:** acknowledge, change status, assign an analyst, and add notes.
- **Investigations:** create a case, optionally link a source and its events, inspect the timeline/evidence/findings, change status/assignee, add notes, and export evidence JSON.
- **Source Intelligence:** searchable source table and related events, alerts, investigations, and approximate fictional locations.
- **Geographic Activity:** Leaflet map with a locally bundled world basemap, country/time filters, selection details, and a keyboard-accessible source list. No external tile service is required.
- **Settings:** local profile, dark/light/system appearance, table density, notification preferences, timezone, row count, and a confirmed reset to the seeded state.

Use **Ctrl+K / Command+K** for workspace search. Use the arrow keys and Enter to select results. Drawers and dialogs support Escape and restore focus. Mobile navigation collapses into a menu; wide tables scroll within their own containers. Reduced-motion preferences are respected.

## Data and persistence

The seeded snapshot is fixed at **12 November 2026, 14:30 UTC**. It contains **8,025 events over seven days**, **336 sessions**, **12 sources**, **6 detection rules**, **8 alerts**, and **3 initial investigations**. The default 24-hour window contains **1,284 events**, split into **856 MongoDB** and **428 Redis** events. Charts and metrics derive from these same records. “Active” means activity within the snapshot's last 30 minutes; this is not a live feed. Previous-period comparisons use available fixture history; the full seven-day range has no preceding fixture window.

Source IPs use documentation-reserved ranges. Organizations, ASNs, locations, analysts, and activity are fictional. Geolocation does not identify an individual. Suspicious command labels are inert mock event strings; nothing executes them.

Alert edits, cases, notes, and preferences are stored in versioned `localStorage` envelopes:

```text
deception.alerts.v1
deception.cases.v1
deception.preferences.v1
```

State belongs to the browser and origin. Ports 5173 and 4173 have separate state. It does not automatically sync through OneDrive or between teammates. OneDrive can sync project files; browser state remains local. Export evidence JSON to retain a shareable copy of a case. Notification preferences do not send messages. A profile email is display-only.

Malformed or incompatible saved state falls back to fixtures. If browser storage is unavailable, changes remain in memory and a visible warning explains that they will not persist. **Settings → Reset local demonstration** restores seeded data and preferences.

## Source organization

```text
src/app/                    Routing, context, repository loading, error boundary
src/components/layout/      Shell, navigation, command search, shared detail views
src/components/ui/          Controls, dialogs, drawers, event feed
src/components/charts/      Data-derived activity chart
src/components/tables/      Sortable and paginated tables
src/pages/                  Nine feature pages and investigation details
src/data/                   Seeded records and typed repository boundary
src/hooks/                  Shared filtering and local persistence
src/lib/                    Selectors, formatting, storage validation
src/types/                  Domain types
src/styles/                 Theme tokens, responsive layouts, focus/motion rules
```

The stack uses React, Vite, TypeScript, Tailwind CSS v4, React Router, Lucide, Recharts, date-fns, and Leaflet. Inter is bundled locally. Feature routes are loaded on demand. No backend or cloud deployment is included. Existing repository code and VM infrastructure are separate from this application.

## Future API integration

Implement `SecurityRepository.loadSnapshot()` in `src/data/repository.ts` and pass that adapter to `WorkspaceProvider`. Normalize server responses to the domain types and preserve IDs across events, sources, sessions, alerts, and cases. Loading, retry, error, and empty states are already present.

The current write operations intentionally update local demonstration state. A real integration must add authenticated server mutations, authorization, response validation, and cache reconciliation at the provider/repository boundary. Replace fixture-specific raw-event/relative-time helpers with server-provided payloads and snapshot time, and namespace or disable demo local-storage overlays. Components can keep consuming the same typed context and props.

## Verification

Verified on Windows with the compatible bundled Node runtime:

- Seven automated tests pass: fixed totals, record relationships, chart/severity reconciliation, alert/case links, persistence, corrupt/unavailable storage, and invalid-state rejection.
- ESLint and the production build pass; the build includes TypeScript checking.
- All nine routes load in the production preview without console errors or warnings.
- Browser checks cover JSON copying; filtered and empty results; pagination; event, rule, and source details; alert acknowledgement/assignment/notes after reload; case creation, notes, and status after reload; map country filtering/selection; theme/density/timezone persistence; reset; keyboard workspace search; and the responsive sidebar.
- At 390 × 844, the activity table scrolls inside its container and the document has no horizontal overflow. Desktop layout was inspected at 1440 × 960. These checks are a focused smoke test, not a formal accessibility audit or a test across every browser.

## Asset credits

The bundled `public/world.geojson` is a simplified **Natural Earth 1:110m Admin 0 Countries** dataset, distributed as public-domain map data. Source: [Natural Earth vector repository](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_admin_0_countries.geojson). Boundaries are cartographic context, not political assertions or real source attribution.

Inter is supplied through `@fontsource/inter`; its font license is included with that package. Other dependencies retain their respective package licenses.
