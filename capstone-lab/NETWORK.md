# Local network isolation

## Architecture and addressing

```text
Windows administrator 192.168.57.1
          | SSH TCP 22 only
          | dedicated host-only adapter #2
Firewall mgmt0 192.168.57.10/24
          +-- dmz0 10.20.10.1/24 -- [capstone-dmz Internal Network]
          |                            +-- DMZ lab0 10.20.10.10/24
          |                                gateway 10.20.10.1
          +-- protected0 10.20.20.1/24 -- [capstone-protected Internal Network]
                                           +-- Protected lab0 10.20.20.10/24
                                               gateway 10.20.20.1
```

All routed forwarding is denied. Administrative SSH reaches internal guests through the firewall's SSH relay. Only the firewall has a host-only adapter. No VM has NAT, a bridged adapter, an Internet uplink, or a public IP. The firewall has no default route. The original VirtualBox adapter at `192.168.56.1` was left unchanged; the dedicated new adapter is `VirtualBox Host-Only Ethernet Adapter #2`.

Current VM resources: firewall 1 GiB / 1 vCPU / 12 GiB disk; DMZ 1 GiB / 1 vCPU / 25 GiB disk; protected 1 GiB / 1 vCPU / 15 GiB disk. CPU execution caps are 80%. The smaller DMZ allocation reduces host RAM use; using one vCPU resolved an early-boot stall. All guests run Ubuntu Server 24.04.5 LTS AMD64.

After completing runtime and reboot tests, the protected test VM was shut down cleanly to conserve host RAM. The firewall and DMZ remain available. Start the protected VM again before repeating tests that require it.

## Rules

| Boundary | Permitted new connections | Other traffic |
| --- | --- | --- |
| Windows → firewall | `192.168.57.1` → `192.168.57.10`, TCP 22 admin and TCP 2222 forwarding-only | Drop |
| Firewall → DMZ | `10.20.10.10`, TCP 22, 6379, 27017 | Drop |
| Firewall → protected | `10.20.20.10`, TCP 22 and test TCP 18080 | Drop |
| DMZ → firewall administration | None | Drop and count |
| DMZ → protected subnet | None | Drop and count |
| DMZ → Windows management subnet | None | Drop and count |
| Routed forwarding through firewall | None | Drop |
| DMZ / protected new outbound connections | None | Drop and count |
| IPv6 | None | Disabled and default-drop |

All three nftables chains (input, output, forward) have default-drop policies. Loopback and established replies to permitted connections are allowed. IPv6 is disabled for current and future interfaces, IPv6 RA/DHCP and link-local addressing are disabled in Netplan, and the `inet` firewall also covers IPv6. Source routing and ICMP redirects are disabled. No guest has shared folders, clipboard sharing, drag-and-drop, USB passthrough, or remote display.

The DMZ's test fixture has been replaced by authenticated protocol simulators on TCP 27017 and 6379. The firewall's unused HTTP fixture was also retired. The protected VM retains its unprivileged TCP 18080 isolation-test fixture. It has a 64 MiB memory limit, 16-task limit, and read-only system protection. The protected VM is currently powered off.

## Administration

From Windows PowerShell:

```powershell
ssh -F 'F:\Capstone-DMZ-Lab\private\ssh-config' capstone-firewall
ssh -F 'F:\Capstone-DMZ-Lab\private\ssh-config' capstone-dmz
ssh -F 'F:\Capstone-DMZ-Lab\private\ssh-config' capstone-protected
```

The guest connections use ProxyJump. Host keys came from trusted local hypervisor serial logs; strict host-key checking is enabled. SSH accepts the `capstone` user with the private key only. Root/password SSH, agent and X11 forwarding, and SSH tunnel devices are disabled. The firewall permits local TCP forwarding only to the two guests' SSH ports and the DMZ simulator ports. See [SIMULATORS.md](SIMULATORS.md) for loopback-only database access.

The `capstone` account has passwordless sudo for administration of these disposable lab VMs. It is not a simulator client identity. The later simulator accounts must have separate, limited privileges.

The private key, console-password files, setup ISOs, and logs are in `F:\Capstone-DMZ-Lab\private`, restricted to the current Windows user and SYSTEM. Do not sync that directory to OneDrive. Live VM disks remain on F:; scripts, documentation, fictional data exports, and non-secret reports can sync to OneDrive.

## Verification and repetition

The initial runtime run passed **32/32 checks**. `isolation-results.json` contains actual addresses, routes, nftables rules/counters, connection results, and unauthorized SSH rejection. The tests verify default-deny rules, no IPv6 or alternate adapters, positive access to both test fixtures, and five blocked outbound paths from each internal guest.

For independent perimeter testing, the DMZ sends raw Ethernet/IP/TCP packets that bypass its own OUTPUT chain. Perimeter counter increases establish actual denial to the protected subnet, Windows management subnet, and firewall administration. Failed connections alone are not treated as proof of isolation.

Run from this project directory while all guests are running:

```powershell
python '.\verify_isolation.py' --simulators
python '.\check_persistence.py'
```

The first command refreshes the guest diagnostic helper and writes a new report. The second reboots the guests and checks changed boot IDs plus unchanged, active firewall policies. **All three guests passed this reboot test.** The actual observations are recorded in `reboot-results.json` and included in `isolation-results.json`.

The deployed rule files are saved in [firewall-configs/firewall.nft](firewall-configs/firewall.nft), [firewall-configs/dmz.nft](firewall-configs/dmz.nft), and [firewall-configs/protected.nft](firewall-configs/protected.nft). These contain configuration only, not credentials.

Simulator read/write operations and post-install isolation checks passed through the temporary public Pinggy circuit from the owner computer; see `simulator-results.json` (55 checks). A separate SSH daemon on management port 2222 allows only named-key forwarding to the two simulators, with no shell, sudo, reverse forwarding, or administrative access. Windows opens the outbound relay; no VM Internet adapter or router forwarding was added. The relay expires after about 60 minutes. OCI and independent remote teammates remain untested. Start the protected guest before repeating the full three-guest isolation procedure.

## Setup procedure

1. `Prepare-Lab.ps1` creates powered-off hardware. `Stage-Ubuntu.ps1` verifies and deploys the downloaded Ubuntu image. Both refuse existing destinations rather than overwrite. Their hardware verifier describes the initial disconnected phase, not final network operation.
2. Create the access-restricted private F: directory and install `pycdlib` under the lab's `tools` folder. With all guests off, run `build_isolation.py`. It creates the admin key and three NoCloud seeds, using MAC-matched interface configuration and explicit `/etc/netplan/60-capstone.yaml` files. It refuses existing seeds.
3. Create a dedicated host-only adapter, check for address conflicts, and assign `192.168.57.1/24`. Attach only firewall NIC 1 to it. Firewall NICs 2/3 and the two guests' sole NICs use the two named internal networks. Keep every cable disconnected.
4. Attach each `Capstone-*-isolation-v1.iso` to SATA port 1. Configure UART1 `0x3F8`, IRQ 4, file output to the corresponding private `Capstone-*-isolation.log`. Use VBoxSVGA graphics and the resource limits above. Boot the guests.
5. Wait until each log's latest `CAPSTONE_ISOLATION_READY` follows any failure marker. Then connect the three firewall cables and each internal guest's sole cable. Execute runtime and persistence verification; stop on failures.

The first deployment exposed a missing `/run/sshd` directory after disabling socket-activated SSH. Rules had loaded and cables remained disconnected. Local console recovery created the directory and reran setup successfully; the seed builder now creates it explicitly. `repair_console.py` is only for that initial recovery and assumes an unused tty2. Do not rerun it blindly on a logged-in console. Historical failure lines are retained in the logs.

## Troubleshooting and rollback

Use the local console to inspect `ip addr`, `ip route`, `sudo nft list ruleset`, and `sudo systemctl status ssh`. Do not add NAT/bridged adapters or disable a firewall to fix connectivity. Validate rules with `sudo nft -c -f /etc/nftables.conf`, then apply the complete file atomically with `sudo nft -f /etc/nftables.conf`.

For emergency isolation, disconnect all three firewall virtual cables and each internal guest's cable. Shut down cleanly from the console or through an ACPI power-button request. Avoid forced power-off during disk writes.

For removal, select only the three `Capstone-*` VMs in VirtualBox; **Remove only** preserves their disks. Deleting files is a separate destructive step: verify every resolved path is inside `F:\Capstone-DMZ-Lab` and preserve required data first. Remove the dedicated host-only adapter #2 only after detaching its VM. Leave the original adapter unchanged.
