import { Monitor, Moon, RotateCcw, ShieldCheck, Sun } from 'lucide-react';
import { useId, useState } from 'react';
import { useWorkspace } from '../../app/context';
import { defaultPreferences } from '../../lib/storage';
import { Button, PageHeading } from '../../components/ui/Primitives';
import { Modal } from '../../components/ui/Drawer';

function Toggle({
  label,
  description,
  checked,
  onChange,
}: {
  label: string;
  description: string;
  checked: boolean;
  onChange: () => void;
}) {
  const id = useId();
  return (
    <div className="setting-row">
      <div>
        <h3 id={id}>{label}</h3>
        <p>{description}</p>
      </div>
      <button
        className={`toggle ${checked ? 'checked' : ''}`}
        role="switch"
        aria-checked={checked}
        aria-labelledby={id}
        onClick={onChange}
      >
        <span />
      </button>
    </div>
  );
}
export default function Settings() {
  const { preferences, updatePreferences, resetLocalState } = useWorkspace();
  const [name, setName] = useState(preferences.name);
  const [email, setEmail] = useState(preferences.email);
  const [confirm, setConfirm] = useState(false);
  return (
    <div className="page settings-page">
      <PageHeading title="Settings" subtitle="Make this demonstration workspace your own" />
      <div className="settings-intro">
        <ShieldCheck size={15} />
        All preferences apply locally. No server settings or real notification services are changed.
      </div>
      <section className="settings-section">
        <div>
          <h2>Profile</h2>
          <p>Your display identity for local analyst notes.</p>
        </div>
        <form
          className="profile-form"
          onSubmit={(event) => {
            event.preventDefault();
            if (name.trim())
              updatePreferences({ ...preferences, name: name.trim(), email: email.trim() });
          }}
        >
          <label>
            Display name
            <input
              required
              maxLength={80}
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </label>
          <label>
            Email address
            <input
              required
              type="email"
              maxLength={120}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
            <span className="field-hint">Display only. No email is sent.</span>
          </label>
          <Button
            type="submit"
            variant="primary"
            disabled={!name.trim() || (name === preferences.name && email === preferences.email)}
          >
            Save profile
          </Button>
        </form>
      </section>
      <section className="settings-section">
        <div>
          <h2>Appearance</h2>
          <p>Choose a comfortable interface for your work.</p>
        </div>
        <div>
          <div className="theme-options" role="group" aria-label="Color theme">
            {(
              [
                { value: 'dark', label: 'Dark', icon: Moon },
                { value: 'light', label: 'Light', icon: Sun },
                { value: 'system', label: 'System', icon: Monitor },
              ] as const
            ).map((option) => (
              <button
                key={option.value}
                className={preferences.theme === option.value ? 'selected' : ''}
                aria-pressed={preferences.theme === option.value}
                onClick={() => updatePreferences({ ...preferences, theme: option.value })}
              >
                <option.icon size={18} />
                {option.label}
              </button>
            ))}
          </div>
          <Toggle
            label="Compact density"
            description="Reduce spacing in data tables."
            checked={preferences.compact}
            onChange={() => updatePreferences({ ...preferences, compact: !preferences.compact })}
          />
        </div>
      </section>
      <section className="settings-section">
        <div>
          <h2>Notification preferences</h2>
          <p>Saved demonstration preferences. No notifications are delivered.</p>
        </div>
        <div>
          <Toggle
            label="Critical alerts"
            description="Mark high-priority notifications as preferred."
            checked={preferences.criticalNotifications}
            onChange={() =>
              updatePreferences({
                ...preferences,
                criticalNotifications: !preferences.criticalNotifications,
              })
            }
          />
          <Toggle
            label="Assignment updates"
            description="Prefer notices when an analyst is assigned."
            checked={preferences.assignmentNotifications}
            onChange={() =>
              updatePreferences({
                ...preferences,
                assignmentNotifications: !preferences.assignmentNotifications,
              })
            }
          />
          <Toggle
            label="Daily digest"
            description="Store a preference for a daily activity summary."
            checked={preferences.digest}
            onChange={() => updatePreferences({ ...preferences, digest: !preferences.digest })}
          />
        </div>
      </section>
      <section className="settings-section">
        <div>
          <h2>Data display</h2>
          <p>Consistent timestamps and table defaults.</p>
        </div>
        <div className="display-preferences">
          <label>
            Timezone
            <select
              value={preferences.timezone}
              onChange={(event) =>
                updatePreferences({
                  ...preferences,
                  timezone: event.target.value as typeof preferences.timezone,
                })
              }
            >
              <option value="UTC">Coordinated Universal Time (UTC)</option>
              <option value="Asia/Kolkata">India Standard Time (IST)</option>
            </select>
          </label>
          <label>
            Default rows per page
            <select
              value={preferences.pageSize}
              onChange={(event) =>
                updatePreferences({ ...preferences, pageSize: Number(event.target.value) })
              }
            >
              {[10, 20, 50].map((value) => (
                <option key={value} value={value}>
                  {value} rows
                </option>
              ))}
            </select>
          </label>
        </div>
      </section>
      <section className="settings-section">
        <div>
          <h2>About the project</h2>
          <p>Deception-as-a-Service</p>
        </div>
        <div>
          <p className="about-description">
            A university cybersecurity capstone frontend for exploring synthetic MongoDB and Redis
            events, detections, and passive investigations.
          </p>
          <dl className="about-properties">
            <div>
              <dt>Application</dt>
              <dd>Deception · 1.0.0</dd>
            </div>
            <div>
              <dt>Data</dt>
              <dd>Fixed demonstration snapshot</dd>
            </div>
            <div>
              <dt>Storage</dt>
              <dd>Local to this browser</dd>
            </div>
            <div>
              <dt>Backend connection</dt>
              <dd>None</dd>
            </div>
          </dl>
          <Button onClick={() => setConfirm(true)}>
            <RotateCcw size={14} />
            Reset local demonstration
          </Button>
        </div>
      </section>
      {confirm && (
        <Modal title="Reset local demonstration" onClose={() => setConfirm(false)}>
          <p>
            This removes your local alert edits, created cases, notes, and preferences, and restores
            the seeded demo. It does not affect any infrastructure.
          </p>
          <div className="dialog-actions">
            <Button onClick={() => setConfirm(false)}>Keep my changes</Button>
            <Button
              variant="primary"
              onClick={() => {
                resetLocalState();
                setName(defaultPreferences.name);
                setEmail(defaultPreferences.email);
                setConfirm(false);
              }}
            >
              Reset demo state
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
}
