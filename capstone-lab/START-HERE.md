# Starting your capstone project

## Verified session: 13 November 2026

The firewall and DMZ were started in visible VirtualBox windows. The DMZ was cleanly shut down, reduced to the approved 1 GB RAM allocation, and booted again. The firewall required an explicitly approved forced restart after becoming unresponsive. Firewall SSH access subsequently worked; both simulator services reported active, and authenticated MongoDB and Redis sample reads succeeded. Local client tunnels listen only on `127.0.0.1:27018` and `127.0.0.1:16379`. The built dashboard responds at `http://127.0.0.1:4173/`. The protected VM remains off because less than 1 GB of host RAM was available after startup. These checks do not repeat the full historical 55-check security suite.

## What to start, in order

Open **Oracle VM VirtualBox Manager** from the Windows Start menu. Start each machine separately and allow Ubuntu to finish booting before starting the next.

1. Select **Capstone-Firewall** and click **Start**. This provides the controlled access path to the database VM.
2. Select **Capstone-DMZ** and click **Start**. MongoDB and Redis simulators start automatically inside Ubuntu; you do not need to log in to the VM console to start them.
3. Start **Capstone-Protected** only when you need to demonstrate or repeat network isolation tests. It is not needed to use the database simulators or frontend dashboard.

A black Ubuntu screen with a `login:` prompt is normal: these are server systems without a desktop. In VirtualBox, double-click a running machine or click **Show** to open its console. If the mouse is captured, press the **right-hand Ctrl key** to release it.

Starting machines one at a time does not reduce the total RAM used by machines that remain running. Check **Task Manager → Performance → Memory → Available** first. Keep roughly 1 GB or more available for Windows after allocating guest RAM, and allow for VirtualBox overhead. Do not force a new VM to start when memory is exhausted. The database VM was originally configured with 2 GB; a 1 GB setting has been approved for a light demonstration. Its actual allocation is visible under **Settings → System → Motherboard → Base Memory**. Changing this setting requires a fully shut-down VM, not a saved state.

## Open the database console

Once the firewall and DMZ are running, open PowerShell and run:

```powershell
cd "C:\Users\Nitti\OneDrive - SSN Trust\Offcourse\capstone-lab"
& '.\Open-Databases.ps1'
```

This opens the existing read-only Python database console, establishes local SSH tunnels, and prints synthetic sample records without displaying passwords. At the `>>>` prompt, try:

```python
show_mongo()
show_redis()
cache.ping()
cache.get('capstone:welcome')
```

Use `exit()` to close the console and its tunnel. It uses reader accounts, so it cannot modify the synthetic data. Do not run another tunnel on the same ports at the same time.

If Windows blocks a PowerShell script, do not change the machine-wide execution policy. The equivalent console command is:

```powershell
python -i '.\open_databases.py'
```

## Start the dashboard

Open a separate PowerShell terminal:

```powershell
cd "C:\Users\Nitti\OneDrive - SSN Trust\Offcourse\deception-dashboard"
npm run dev
```

Keep that terminal open, then visit **http://127.0.0.1:5173/**. If it says the port is already in use, check whether the dashboard is already running and open that address; do not start duplicate servers. Dependencies are already installed on this computer. On a fresh computer, follow the dashboard README and install dependencies first.

For a lighter demonstration using the already-built application, run `npm run preview` instead of `npm run dev`, then open **http://127.0.0.1:4173/**. This is the mode started on 13 November 2026. To rebuild after source changes, run `npm run build` before starting preview.

The dashboard uses fixed mock data and can run without any VM. It is not yet connected to the actual simulator events. A healthy indicator on the dashboard is therefore not proof that a VM is running.

## Optional temporary remote access

Remote team access is separate from local startup. It uses the existing restricted SSH account and a temporary free Pinggy relay. Only enrolled SSH keys can use it. From the `capstone-lab` directory, the existing startup procedure is:

```powershell
& '.\Start-Pinggy.ps1'
```

That procedure verifies restrictions, tests the simulators, checks the pinned relay host key, starts the temporary relay, and updates connection material. The endpoint expires after approximately one hour and changes when restarted. An old endpoint is not evidence of an active relay. Do not expose database ports directly or add NAT/bridged VM adapters.

## Shut down cleanly

1. Type `exit()` in the database console to close its tunnel.
2. In each VM window, use **Machine → ACPI Shutdown**, then wait until VirtualBox reports **Powered Off**. Shut down the protected VM and DMZ before the firewall. Avoid **Power Off**, which is equivalent to pulling the plug.
3. Press **Ctrl+C** in the dashboard terminal to stop its development server.

Project scripts and documentation are in OneDrive. VM disks and private credentials remain under `F:\Capstone-DMZ-Lab`; do not copy private keys or passwords into OneDrive or the report.
