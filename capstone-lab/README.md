# Local capstone lab

**Current status:** both protocol simulators passed 55 client/security checks, including a successful run through the temporary public Pinggy circuit. Full DMZ reboot and 10 forwarding-only SSH restrictions were also verified. See [the access guide](output/pdf/Capstone%20Database%20Access%20Guide.pdf), [client package](Capstone%20Team%20Access.zip), and `relay-status.json` for the expiring endpoint. Only the owner test key is enrolled; teammates must provide their own public keys. No VPN, router forwarding, paid service, public database listener, or VM Internet adapter was added. Current DMZ resources are 1 GiB / 1 vCPU; other guests use 1 GiB / 1 vCPU. The protected VM is off to conserve RAM. Earlier phase descriptions below are historical.

This lab uses VirtualBox on Windows. It contains no AI, dashboard, profiling, or other capstone components. MongoDB and Redis will be protocol simulators, using synthetic data only; no real database engines are installed in phase 1.

## Updated installation status

The DMZ VM has now booted successfully in VirtualBox. Its serial log confirms Ubuntu 24.04.5 LTS, creation of the `capstone` account (UID 1000, sudo group), and completion of cloud-init after 39 seconds. The virtual network cable remains disconnected. The firewall and protected VMs have not yet been bootstrapped. Console authentication, simulator operations, and runtime isolation tests have not yet been performed.

The initial first boot waited for DHCP with the cable disconnected. A replacement NoCloud seed with optional static networking (`10.20.10.10/24`, no gateway, no IPv6 autoconfiguration) resolved the wait. `Capstone-DMZ-seed-v2.iso` is attached. The display controller is now VBoxSVGA to avoid the initial VMSVGA console warning. The console login file and serial log are under `F:\Capstone-DMZ-Lab\private`, with Windows folder access restricted to the current user and SYSTEM; credentials are not stored in OneDrive. Username: `capstone`. Read the password from `Capstone-DMZ-login.txt` in that private directory.

On 12 November 2026, the user requested deletion of `ubu` and `ubunt`. Both were unregistered and deleted after verifying their UUIDs, exact folders, and powered-off state. Attached ISO media were detached first and preserved. References below to preserving these VMs describe the earlier phase-1 operation, not their current existence.

The next installation step uses Canonical's official Ubuntu Server 24.04 LTS AMD64 cloud image instead of an interactive installer. Its VMDK SHA-256 is `9A1E3959C9F4AD9D4752101FD4FF9A43191FB7D72E61FA20E033F9FD235CE794`, verified against the official HTTPS checksum file. `Stage-Ubuntu.ps1` clones this image into separate VDI system disks, resizes them to the approved capacities, and attaches them while preserving the original empty disks. Rerunning the staging script intentionally stops if a destination already exists.

System-disk staging does not mean first-boot setup is complete. Cloud-init account provisioning, first boot, login verification, and runtime tests remain pending. The most recent preflight found only about 900 MiB of free host RAM; guests must remain powered off until sufficient memory is available. Project documents and scripts live in SSN OneDrive; active VM disks remain on F:.

## Phase 1: VM hardware

The approved deployment creates only these new VMs under `F:\Capstone-DMZ-Lab`. It does not modify the existing `ubu` or `ubunt` machines or VirtualBox's default machine directory.

| VM | RAM | vCPU | Dynamic disk maximum | Network adapters |
| --- | ---: | ---: | ---: | --- |
| Capstone-Firewall | 1 GiB | 1 | 12 GiB | management, DMZ, protected |
| Capstone-DMZ | 3 GiB | 2 | 25 GiB | DMZ only |
| Capstone-Protected | 1 GiB | 1 | 15 GiB | protected only |

All adapters initially use Internal Network mode with their virtual cables disconnected. No NAT, bridged, host-only, port forwarding, public ports, shared folders, shared clipboard, drag-and-drop, remote display, USB passthrough, or nested virtualization is configured. CPU execution is capped at 80% per VM. No VM is started by this script. Dynamic disks may eventually consume 52 GiB combined; allow extra space for installation media, logs, and snapshots.

`Prepare-Lab.ps1` checks for an existing destination or conflicting VM names, creates VM hardware and storage, then runs `Verify-Lab.ps1`. Existing destinations cause it to stop rather than overwrite. If creation fails partway through, inspect the named new VMs and folder before recovery; do not rerun blindly.

To reproduce from PowerShell, run `& '.\Prepare-Lab.ps1'` from this directory. It needs access to VirtualBox's management interface and write access to F:. To recheck without recreating, run `& '.\Verify-Lab.ps1'`. Neither script requires a persistent execution-policy change.

Verification writes `phase1-verification.json` and per-VM hardware descriptions inside the F: lab directory. Passing these checks verifies hardware configuration only, not packet filtering or runtime isolation.

## Proposed addressing for the networking phase

```text
Windows authorized test client
           |
management/test segment (host-only link to be configured later)
           |
  Firewall: management 192.168.56.10 (tentative; check collisions first)
           +-- capstone-dmz: 10.20.10.1/24
           |       +-- DMZ simulator VM: 10.20.10.10/24
           |
           +-- capstone-protected: 10.20.20.1/24
                   +-- Protected test VM: 10.20.20.10/24
```

These are planned addresses, not addresses assigned in phase 1. Only the firewall will attach to Windows through a dedicated host-only adapter; the two other VMs will remain on separate internal networks. No second network adapters will be added to the DMZ or protected guest. There is no Internet uplink in the initial lab.

## Remaining phases (not yet executed)

1. Install minimal Ubuntu Server AMD64 on each VM using verified official media. Check free physical RAM first; target at least 7 GiB available for the combined 5 GiB guest allocation and virtualization overhead. Keep virtual cables disconnected during installation. Use the VirtualBox console for initial administration.
2. Configure static addresses and default-deny guest/firewall policies before connecting cables. Enable only the dedicated management/test path. Account for IPv6 and ensure no alternate adapters bypass policy.
3. Install unprivileged, resource-limited MongoDB and Redis protocol simulators in the DMZ, with authentication and synthetic records. Ports 27017 and 6379 are accessible only through the authorized test path. Document supported client operations and simulator limitations explicitly.
4. Execute authorized read/write and unauthorized-client tests. Verify DMZ-to-protected, DMZ-to-Windows and gateway-management denial; verify firewall counters as well as connection failures so a missing route or inactive service is not mistaken for firewall enforcement.
5. Consider external access only after isolation checks and separate approval. Local success does not establish public Internet accessibility or OCI-specific isolation.

No runtime, database or firewall tests should be marked passed before execution.

## Rollback for phase 1

The three new VMs should remain powered off. In VirtualBox Manager, select only `Capstone-Firewall`, `Capstone-DMZ`, and `Capstone-Protected`, and choose Remove. Choose **Remove only** to preserve their disks. Deleting their files is a separate destructive step: verify every path is under `F:\Capstone-DMZ-Lab` and save anything needed first. Never remove `ubu` or `ubunt` as part of this lab's rollback.

## Troubleshooting

- **Access denied from VBoxManage:** the restricted shell may not access the Windows VirtualBox COM service. Use the authorized normal-user management context; do not disable host security software.
- **Low memory:** close unneeded applications yourself, then recheck available RAM. Do not start all guests while the host is under memory pressure.
- **No bootable medium:** expected before phase 2; no operating system or installation ISO has been attached.
- **No network connectivity:** expected in phase 1; all virtual cables are disconnected.
- **Disk space:** watch both F: for growing disks and C: for Windows paging and normal operation. Do not create snapshots without checking storage headroom.

Reference: [Oracle VirtualBox networking documentation](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html).
