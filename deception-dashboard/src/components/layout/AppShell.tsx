import { ChevronRight, CircleHelp, Command, Menu, Search, ShieldCheck, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { useWorkspace } from '../../app/context';
import { initials } from '../../lib/format';
import { navigation } from './navigation';
import { CommandPalette } from './CommandPalette';
import { GlobalDetails } from './GlobalDetails';
import { Modal } from '../ui/Drawer';
import { Button, IconButton, StatusIndicator } from '../ui/Primitives';

export function AppShell() {
  const { alerts, preferences, closeDetail, storageError } = useWorkspace();
  const [mobileOpen, setMobile] = useState(false);
  const [commandOpen, setCommand] = useState(false);
  const [helpOpen, setHelp] = useState(false);
  const openAlerts = alerts.filter((alert) => alert.status !== 'resolved').length;
  useEffect(() => {
    const listener = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        setCommand((value) => !value);
      }
      if (event.key === 'Escape') setMobile(false);
    };
    window.addEventListener('keydown', listener);
    return () => window.removeEventListener('keydown', listener);
  }, []);
  return (
    <div className="application">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      {mobileOpen && (
        <button
          className="sidebar-backdrop"
          aria-label="Close navigation"
          onClick={() => setMobile(false)}
        />
      )}
      <aside className={`sidebar ${mobileOpen ? 'mobile-open' : ''}`} aria-label="Main navigation">
        <Link
          to="/"
          className="brand"
          onClick={() => {
            setMobile(false);
            closeDetail();
          }}
        >
          <svg viewBox="0 0 32 32" aria-hidden>
            <path d="m5 9 11-6 11 6v14l-11 6-11-6zm0 0 11 6 11-6M16 15v14" />
          </svg>
          <div>
            <strong>Deception</strong>
            <span>Security Operations</span>
          </div>
        </Link>
        <button
          className="mobile-sidebar-close icon-button"
          aria-label="Close navigation"
          onClick={() => setMobile(false)}
        >
          <X size={18} />
        </button>
        <div className="workspace-name">
          <span className="workspace-icon">C</span>
          <div>
            <strong>Capstone lab</strong>
            <span>Personal workspace</span>
          </div>
        </div>
        <nav>
          {navigation.map((group) => (
            <div className="nav-group" key={group.label}>
              <h2>{group.label}</h2>
              {group.items.map((item) => (
                <NavLink
                  end={item.to === '/'}
                  to={item.to}
                  key={item.to}
                  className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                  onClick={() => {
                    setMobile(false);
                    closeDetail();
                  }}
                >
                  <item.icon size={17} strokeWidth={1.65} />
                  <span>{item.label}</span>
                  {item.to === '/alerts' && openAlerts > 0 && (
                    <span className="nav-count">{openAlerts}</span>
                  )}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="environment-block">
            <div>
              <StatusIndicator label="Environment healthy" />
              <span className="environment-subtitle">2 simulated services operational</span>
            </div>
            <span className="demo-chip">Demo</span>
          </div>
          <Link to="/settings" className="user-profile" onClick={() => setMobile(false)}>
            <span className="avatar">{initials(preferences.name) || 'AM'}</span>
            <div>
              <strong>{preferences.name}</strong>
              <span>Demo analyst</span>
            </div>
            <ChevronRight size={14} />
          </Link>
        </div>
      </aside>
      <div className="workspace-content">
        <header className="topbar">
          <div className="topbar-left">
            <IconButton
              label="Open navigation"
              className="menu-button"
              onClick={() => setMobile(true)}
            >
              <Menu size={19} />
            </IconButton>
            <span className="topbar-workspace">Workspace</span>
            <ChevronRight size={12} />
            <span>Capstone environment</span>
          </div>
          <div className="topbar-actions">
            <button
              className="command-trigger"
              aria-label="Search workspace"
              aria-keyshortcuts="Control+k Meta+k"
              onClick={() => setCommand(true)}
            >
              <Search size={14} />
              <span>Search workspace</span>
              <kbd>
                <Command size={10} /> K
              </kbd>
            </button>
            <button className="demo-indicator" onClick={() => setHelp(true)}>
              <span />
              Demo data
            </button>
            <IconButton label="About this demonstration" onClick={() => setHelp(true)}>
              <CircleHelp size={17} />
            </IconButton>
          </div>
        </header>
        <main id="main-content" className="main-content">
          {storageError && (
            <div className="storage-warning" role="alert">
              {storageError}
            </div>
          )}
          <Outlet />
        </main>
        <footer className="app-footer">
          <span>
            <ShieldCheck size={12} /> Deception-as-a-Service
          </span>
          <span>
            Fixed demonstration snapshot <i>·</i> No live infrastructure connected
          </span>
        </footer>
      </div>
      <GlobalDetails />
      {commandOpen && <CommandPalette onClose={() => setCommand(false)} />}{' '}
      {helpOpen && (
        <Modal title="A safe space to investigate" onClose={() => setHelp(false)}>
          <div className="about-mark">
            <ShieldCheck size={28} />
          </div>
          <p>
            This is a frontend-only university capstone demonstration. All events, alerts,
            identities, and network intelligence are fictional.
          </p>
          <p>
            The dataset is anchored to <strong>12 November 2026 at 14:30 UTC</strong>. Health
            indicators describe mock services, not your virtual machines.
          </p>
          <p>
            Alerts, investigation notes, and settings are saved in this browser. No backend API,
            database server, SIEM, LLM, or geolocation service is contacted.
          </p>
          <div className="dialog-actions">
            <Button variant="primary" onClick={() => setHelp(false)}>
              Understood
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
}
