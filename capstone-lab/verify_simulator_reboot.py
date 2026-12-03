"""Reboot the DMZ guest and verify automatic startup, policy and data persistence."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).parent
CONFIG = r'F:\Capstone-DMZ-Lab\private\ssh-config'

def ssh(command, timeout=20):
    result = subprocess.run(['ssh', '-F', CONFIG, 'capstone-dmz', command],
                            capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Guest command unavailable')
    return result.stdout.strip()

def state():
    return {
        'boot_id': ssh('cat /proc/sys/kernel/random/boot_id'),
        'rules_sha256': hashlib.sha256(ssh('sudo -n nft -s list ruleset').encode()).hexdigest(),
        'state_file_hashes': ssh('sudo -n sha256sum /var/lib/capstone-mongo/state.json /var/lib/capstone-redis/state.json'),
        'services': ssh('set -e; systemctl is-active capstone-mongo; systemctl is-active capstone-redis').splitlines(),
        'enabled': ssh('set -e; systemctl is-enabled capstone-mongo; systemctl is-enabled capstone-redis').splitlines(),
        'fixture': ssh('systemctl is-active capstone-fixture || true'),
    }

report = {'recorded_at': datetime.now().astimezone().isoformat(), 'passed': False}
try:
    before = state()
    report['before'] = before
    result = subprocess.run(['ssh', '-F', CONFIG, 'capstone-dmz', 'sudo -n systemctl reboot'],
                            capture_output=True, text=True, timeout=20)
    if result.returncode not in (0, 255):
        raise RuntimeError('DMZ reboot request failed')
    print('DMZ reboot requested; waiting for a new boot ID and automatic service startup.', flush=True)
    deadline = time.monotonic() + 180
    after = None
    while time.monotonic() < deadline:
        try:
            candidate = state()
            if candidate['boot_id'] != before['boot_id'] and candidate['services'] == ['active', 'active']:
                after = candidate
                break
        except (RuntimeError, subprocess.TimeoutExpired):
            pass
        time.sleep(3)
    if after is None:
        raise RuntimeError('Guest did not return with both services automatically active within 180 seconds')
    report['after'] = after
    checks = {
        'new_boot_id': before['boot_id'] != after['boot_id'],
        'both_services_auto_started': after['services'] == ['active', 'active'],
        'both_services_enabled': after['enabled'] == ['enabled', 'enabled'],
        'firewall_unchanged': before['rules_sha256'] == after['rules_sha256'],
        'data_files_unchanged': before['state_file_hashes'] == after['state_file_hashes'],
        'obsolete_fixture_still_stopped': after['fixture'] == 'inactive',
    }
    report['checks'] = checks
    for name, passed in checks.items():
        print(('PASS: ' if passed else 'FAIL: ') + name, flush=True)
    if not all(checks.values()):
        raise RuntimeError('A reboot persistence check failed')
    print('Re-running standard-client and isolation tests after the full VM reboot.', flush=True)
    result = subprocess.run([sys.executable, str(HERE / 'test_simulators.py')])
    report['client_test_exit_code'] = result.returncode
    report['passed'] = result.returncode == 0
except Exception as error:
    report['error'] = type(error).__name__ + ': ' + str(error)
    print('Verification stopped: ' + report['error'], flush=True)
finally:
    (HERE / 'simulator-reboot-results.json').write_text(json.dumps(report, indent=2))
if not report['passed']:
    raise SystemExit(1)
print('PASS: full VM reboot, automatic simulator startup, preserved data, firewall policy and client tests.')
