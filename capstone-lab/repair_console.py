"""Recover initial offline SSH setup using only the guest's local console."""
from pathlib import Path
import argparse
import subprocess
import time

vbox = r'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
private = Path(r'F:\Capstone-DMZ-Lab\private')
def control(name, *args):
    result = subprocess.run([vbox, 'controlvm', name, *args], capture_output=True, timeout=30)
    if result.returncode:
        raise RuntimeError('VirtualBox console operation failed; no credentials printed')

parser = argparse.ArgumentParser()
parser.add_argument('roles', nargs='*', choices=['Firewall', 'Protected', 'DMZ'], default=['Firewall', 'Protected'])
args = parser.parse_args()
for role in args.roles:
    name = 'Capstone-' + role
    password = next(line.removeprefix('Password: ') for line in (private / (name + '-login.txt')).read_text().splitlines() if line.startswith('Password: '))
    # Switch to a fresh Linux virtual terminal, then log in to the isolated console.
    control(name, 'keyboardputscancode', '1d', '38', '3c', 'bc', 'b8', '9d')
    time.sleep(2)
    control(name, 'keyboardputstring', 'capstone')
    control(name, 'keyboardputscancode', '1c', '9c')
    time.sleep(2)
    control(name, 'keyboardputstring', password)
    control(name, 'keyboardputscancode', '1c', '9c')
    time.sleep(3)
    control(name, 'keyboardputstring', 'sudo install -d -m 0755 /run/sshd; sudo /usr/local/sbin/capstone-isolation-setup')
    control(name, 'keyboardputscancode', '1c', '9c')
    print(name + ': local recovery command submitted; inspect serial completion marker.')
