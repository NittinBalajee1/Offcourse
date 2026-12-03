"""Reboot all three guests once and verify unchanged firewall policies."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

config = r'F:\Capstone-DMZ-Lab\private\ssh-config'
roles = ['Firewall', 'DMZ', 'Protected']
def ssh(role, command, timeout=20):
    return subprocess.run(['ssh', '-F', config, 'capstone-' + role.lower(), command],
                          capture_output=True, text=True, timeout=timeout)

before = {}
for role in roles:
    boot = ssh(role, 'cat /proc/sys/kernel/random/boot_id')
    rules = ssh(role, 'sudo -n nft -s list ruleset')
    if boot.returncode or rules.returncode:
        raise SystemExit('Cannot record pre-reboot state for ' + role)
    before[role] = {'boot_id': boot.stdout.strip(), 'policy_sha256': hashlib.sha256(rules.stdout.encode()).hexdigest()}
for role in ['DMZ', 'Protected', 'Firewall']:
    result = ssh(role, 'sudo -n systemctl reboot')
    if result.returncode not in (0, 255):
        raise SystemExit('Reboot request failed for ' + role)
print('Reboot requested for all three guests. Checking for new boot IDs.', flush=True)
deadline = time.monotonic() + 240
results = {}
while time.monotonic() < deadline and len(results) < 3:
    for role in roles:
        if role in results:
            continue
        try:
            boot = ssh(role, 'cat /proc/sys/kernel/random/boot_id', timeout=12)
            if boot.returncode or boot.stdout.strip() == before[role]['boot_id']:
                continue
            rules = ssh(role, 'sudo -n nft -s list ruleset')
            enabled = ssh(role, 'systemctl is-active nftables')
            digest = hashlib.sha256(rules.stdout.encode()).hexdigest()
            if rules.returncode == 0 and enabled.stdout.strip() == 'active':
                results[role] = {'new_boot_id': boot.stdout.strip(), 'policy_sha256': digest,
                                 'passed': digest == before[role]['policy_sha256'], 'nftables_active': True}
                print(role + ': ' + ('PASS' if results[role]['passed'] else 'FAIL') + ' reboot persistence', flush=True)
        except subprocess.TimeoutExpired:
            pass
    if len(results) < 3:
        time.sleep(3)
report = {'before': before, 'after': results, 'passed': len(results) == 3 and all(item['passed'] for item in results.values())}
(Path(__file__).parent / 'reboot-results.json').write_text(json.dumps(report, indent=2))
if not report['passed']:
    raise SystemExit('Reboot persistence verification incomplete or failed; inspect reboot-results.json')
path = Path(__file__).parent / 'isolation-results.json'
isolation = json.loads(path.read_text())
isolation['reboot_persistence'] = report
isolation['limitations'] = [item for item in isolation['limitations'] if not item.startswith('Reboot persistence')]
path.write_text(json.dumps(isolation, indent=2))
