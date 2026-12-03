# MongoDB and Redis protocol simulators

Both services run in `Capstone-DMZ` as separate, unprivileged system users. These are deliberately limited simulators, not MongoDB or Redis database engines. They contain entirely fictional data and never evaluate supplied code or execute system commands. No public database ports or VM Internet adapters were added. A temporary public Pinggy relay now reaches a separate forwarding-only SSH listener; see the access guide and `relay-status.json` for its expiring endpoint.

## Connect

From this folder in Windows PowerShell:

```powershell
& '.\Connect-Simulators.ps1'
```

Keep that terminal open. In a second terminal, run:

```powershell
python '.\sample_clients.py'
```

The sample uses reader credentials and displays the synthetic records through standard PyMongo and redis-py clients. Credentials are loaded automatically from `F:\Capstone-DMZ-Lab\private\simulator-client.json`; they are never printed or saved to OneDrive. The SSH key and console passwords also remain in that private directory.

| Service | Guest listener | Windows tunnel endpoint | Scope |
| --- | --- | --- | --- |
| MongoDB simulator | `10.20.10.10:27017` | `127.0.0.1:27018` | `capstone.records` only |
| Redis simulator | `10.20.10.10:6379` | `127.0.0.1:16379` | Database 0, `capstone:` keys only |

The firewall admits these ports only from its DMZ interface; Windows cannot connect directly. Local forwarding is bound explicitly to loopback, never `0.0.0.0`. SSH encrypts Windows-to-firewall traffic; the final firewall-to-DMZ hop uses the isolated internal virtual network. Application TLS is not implemented, and direct Internet exposure is not approved.

MongoDB connection options: `authSource=capstone`, `authMechanism=SCRAM-SHA-256`, `directConnection=true`, `retryWrites=false`. Pass the selected username/password separately, as in `sample_clients.py`. Redis clients must select RESP2 (`protocol=2`).

Each service has independent `project_reader` and `project_writer` accounts. Readers can query only the synthetic namespace. Writers can also modify/delete records there. MongoDB uses SCRAM-SHA-256 stored/server keys; Redis verifies a salted PBKDF2 hash. Server configs contain verifiers rather than plaintext passwords and are readable only by root and the corresponding service group. The `capstone` SSH account is an administrator and is distinct from simulator users.

## Supported behavior and limits

MongoDB: initial `hello` / legacy `isMaster`, SCRAM-SHA-256 authentication, ping, simulator-labelled build info, listing the single database/collection, equality filters, inserts, `$set` updates without upsert, deletes, and the basic `count` command. PyMongo adds ObjectIds normally. Only `capstone.records` exists. Results return a closed cursor with at most 100 records; paging/getMore, projection, sorting, aggregation, query operators, sessions, transactions, replication, compression, TLS, and write-concern guarantees beyond this local simulator are unsupported. MongoDB's reported wire compatibility is a bounded handshake profile, not a claim of full server compatibility.

Bounds: 256 documents, 16 KiB per document, nesting depth 12, 16 writes per batch, 512 KiB wire messages/responses, and 4 MiB serialized state. Oversized responses fail with an error; narrow the filter or lower the query limit. Unsupported commands and `$where` are rejected. No `eval` implementation exists.

Redis: named-user AUTH, PING, GET, SET without options, EXISTS and DEL with up to 32 keys, SELECT 0, QUIT, and benign CLIENT SETINFO metadata used by redis-py. Keys must start with `capstone:` and be at most 256 bytes; values are limited to 16 KiB, with 256 total keys and 4 MiB serialized state. RESP3, expiration, scripting, pub/sub, transactions, modules, and server configuration/administration are unsupported. CONFIG, EVAL, MODULE, and SHUTDOWN return errors.

Both services allow at most 32 simultaneous connections and enforce request timeouts and bounded frames. Mutations use an atomic JSON-file replacement. Service-restart persistence was tested; this is not a production crash-recovery or power-loss durability implementation.

Protocol references: [MongoDB wire protocol](https://www.mongodb.com/docs/manual/reference/mongodb-wire-protocol/), [MongoDB SCRAM](https://www.mongodb.com/docs/manual/core/security-scram/), [Redis RESP specification](https://redis.io/docs/latest/develop/reference/protocol-spec/).

## Service controls and storage

| Unit / Unix user | RAM limit | CPU quota | State directory |
| --- | --- | --- | --- |
| `capstone-mongo` | 160 MiB | 25% of one CPU | `/var/lib/capstone-mongo` |
| `capstone-redis` | 96 MiB | 25% of one CPU | `/var/lib/capstone-redis` |

Both units are enabled at boot, use 32-task and 128-file limits, have no Linux capabilities, and enable no-new-privileges, read-only system/home protection, private devices/temporary files, and namespace restrictions. Code under `/opt/capstone-sim` is root-owned and not writable by the service users. No privileged containers or host mounts are used.

Inspect through SSH:

```powershell
ssh -F 'F:\Capstone-DMZ-Lab\private\ssh-config' capstone-dmz
```

Then use `sudo systemctl status capstone-mongo capstone-redis`, or inspect `sudo journalctl -u capstone-mongo -u capstone-redis`. To restart, use `sudo systemctl restart capstone-mongo capstone-redis`. Logs do not record request bodies or passwords.

Active state stays on F: inside the VM disk. `Export-SyntheticData.ps1` exports both state files to this OneDrive project's `synthetic-data` directory and creates `readable-snapshot.json`. The raw backups encode BSON and binary Redis data with base64 to preserve types. Only simulator data is exported, not authentication configs. Fresh exports overwrite the snapshot files; preserve a separate copy before restoring or changing data.

## Executed verification

`simulator-results.json` records **55/55 passed checks** using PyMongo 4.19.0 and redis-py 6.4.0. Checks cover synthetic reads, writes, updates/deletes, reader restrictions, wrong/missing passwords, forbidden namespaces, dangerous/unsupported commands, malformed frames, oversized responses, service-restart persistence, exact listener addresses, effective service limits, absence of real server binaries, and post-install guest/perimeter isolation. Raw packet tests bypassed the DMZ guest's own firewall and verified perimeter drop counters.

Full DMZ VM reboot verification also passed: a new boot ID, automatic startup of both enabled simulator services, identical saved-data hashes, unchanged firewall policy, and the obsolete fixture remaining stopped. All 55 client/security checks passed again after that VM reboot. Evidence is in `simulator-reboot-results.json`. To repeat this sequence, run `python '.\verify_simulator_reboot.py'` with both firewall and DMZ running and manual client tunnels closed.

Close manually opened tunnels before running `python '.\test_simulators.py'`; it opens and closes its own loopback tunnel. To exercise the active public circuit, add `--tunnel-config 'F:\Capstone-DMZ-Lab\private\team-public-ssh-config' --tunnel-host capstone-team-public`. All 55 checks passed through that public circuit from the owner computer. Temporary write-test records are removed on success. The protected VM stayed off to conserve RAM; perimeter rules were exercised with packet counters. Full three-guest isolation and reboot persistence passed in the preceding phase. Independent remote teammate access is not yet tested; only the owner key is enrolled.

## Reproduce, troubleshoot, or roll back

After the isolated VMs and SSH administration are configured, fetch the client/BSON wheels listed and hashed in `simulator-dependencies.json`. Keep Linux wheels in `F:\Capstone-DMZ-Lab\wheels`, host clients in `client-tools`, and ISO tools in `tools`. Run `deploy_simulators.py`: it transfers code offline, creates users and salted verifiers, installs sandboxed systemd units, validates and atomically applies narrow firewall changes, permits only the reviewed SSH relay destinations, and retires the old firewall/DMZ HTTP fixtures. Then run the integration test and export synthetic data. Existing client credentials are reused rather than silently rotated.

If ports are unavailable, check both VMs are running, SSH key access works, the tunnel terminal is open, and the chosen local ports are unused. For authentication errors, use the correct engine-specific account and Mongo authSource or Redis RESP2 settings. An unsupported-operation error can be expected simulator behavior; consult the supported list. Do not disable firewalls or add NAT/bridged networking.

To stop the services while preserving data, run `sudo systemctl disable --now capstone-mongo capstone-redis` inside the DMZ. Roll back networking by validating and applying `/etc/nftables.pre-simulator.conf` on both DMZ and firewall, and remove only the two database destinations from the firewall SSH `PermitOpen` list after validating with `sshd -t`. Keep guest SSH destinations. Restoring the old firewall file does not restart retired HTTP fixtures. Never flush rules without applying a complete replacement.

For data restore, first stop both services, preserve their current state, transfer the selected raw state backups, restore ownership to the matching service user with mode 0600, then start the services and rerun verification. Do not overwrite live state or copy credential files into OneDrive.
