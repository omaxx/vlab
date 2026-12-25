# Plan

Postponed things: features to add, open decisions, known issues and housekeeping.

## Features to add

- **vQFX config injection**: `jnpr/vqfx` boots with the factory config (root/Juniper, DHCP on em0 and every xe port).
  Add `conf_file`/`vars` like vMX; first test whether the vQFX RE reads a metadata disk like vMX, else use another method
  (e.g. console).
- **Parallel provisioning**: use the async `vlab.ssh.SSH` class (`asyncio.gather`) to provision many servers or
  network devices at once.
- **`-t TOPOLOGY` for start/stop/delete**: act on all devices of a topology file; regular networks (mgmt-1) are kept.
- **Copy base images to a remote host**: today they must already be in `/var/lib/vlab/images/` on the server.
- **Console helper**: run CLI commands over the serial console (telnet 127.0.0.1:<port>), e.g. for factory-config
  devices; a throwaway script for this was used while testing vQFX.

## Open decisions

- **Async vlab**: host/spec/virt/cli stay sync, with asyncssh behind `SyncSSH` (event loop in a background thread).
  Revisit when merging with the other asyncssh project or when vlab needs parallel deploys.
- **Test topology vs sp lab on mgmt-1**: both use 172.255.1.1–.5 (srv-1/vmx-1/vqfx-1/vmx-2 vs BB11–PE11), so they
  can't run side by side. Renumber the test topology (e.g. 172.255.1.200+) or keep one lab at a time.
- **`develop` branch**: unused since the short-lived branch workflow (still at 74ac91c); delete it locally and on GitHub?

## Known issues

- **Redeploy of an existing VM fails**: `deploy -t` stops with `domain '<vm>' already exists` if a VM of the topology is
  defined. Partial redeploys need `-d` per device (or delete first).
- **Unknown spec keys are silently ignored**: e.g. an old `config:` (now `conf_file:`) loads with no router config
  and no error. Make unknown keys an error.
- **libvirt noise on deploy**: `libvirt: Network Driver error : Network not found ...` is printed for every lookup
  of a not-yet-created network (libvirt's default error handler); harmless, but hides real output.
- **vQFX image name vs version**: files are named 20.2, but the RE runs Junos 19.4R1.10.

## Housekeeping

- **`gh` not installed**: needed to open/merge PRs from the shell; today PRs are opened on github.com or `main` is
  fast-forwarded by hand.
- **`topology/test.yaml/devices/vqfx-1.yaml`** duplicates the vqfx-1 entry of `topology.yaml`; keep both in sync
  or drop the standalone file.
- **`~/.ssh/known_hosts`** has an entry for 127.0.0.1 (added to test `vlab --host 127.0.0.1`).
