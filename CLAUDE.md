# vlab: rules and conventions

Virtual lab on libvirt/QEMU: lab specs (YAML/JSON/Jsonnet) deployed to a host. Overview and spec format:
[README.md](README.md). Host setup: [VLAB.md](VLAB.md). Postponed work: [PLAN.md](PLAN.md).

## Commands

```shell
uv sync                 # install (dev group: pytest, mypy)
uv run pytest -q        # all tests; must pass before every commit
uv run mypy src         # strict mode; must stay clean
uv run vlab --help      # CLI: deploy, start, stop, delete, list vms|vnets; -H/--host or VLAB_HOST for a remote host
```

## Terminology (code, CLI, docs, replies)

- **host**: the hypervisor running libvirt/QEMU (`Host`, `vlab/host.py`). Never "node" or "server" in code.
- **device**: a lab device spec (`spec.Device` subclasses: `Linux`, `VMX`, `VQFX`) → one or more VMs + internal VNets.
  Each device type names its own VMs (Linux: VM name = device name; Junos: `<name>~re0`, `<name>~fpc0`).
- **network**: a lab network spec (`spec.Network`) → one libvirt VNet, always managed.
- **VM / VNet**: libvirt domain / network objects in `vlab.virt`.
- Don't use "node" at all.

## Architecture

- Layers: `spec` (Device, Network, Topology, loaded from files) → `virt` (VM, VNet, libvirt API) on a `Host`.
- **Every command on the host goes through `Host.run()`/`Host._proc()`** (no direct `subprocess`, `open()` or `os.*`
  on host paths elsewhere): that is what makes `--host` (remote over SSH) work. libvirt only via `virt.api._connect(host)`.
- Remote host: one asyncssh connection (`vlab/ssh.py`) carries commands and libvirt (remote libvirt-sock forwarded).
  `SSH` is async and vlab-agnostic (kept reusable for parallel provisioning); `SyncSSH` adapts it for vlab's sync code.
  asyncssh is imported only for remote hosts.
- Specs and templates are loaded and rendered locally; `resolve(spec_dir)` loads `vars_file` and renders templates,
  so errors show before anything changes on the host. Load everything first, then change the host.
- vlab tags what it creates with libvirt `<metadata>` (namespace https://omaxx.net/vlab) and never touches objects
  without it (`kind: -` in `list vnets`).
- Device networks (p2p links, internal) default to MTU 9100.

## Spec and topology conventions

- Topology files keep only device → port → network relations; device config goes to `vars_file: vars/<device>.jsonnet`
  (common part in `vars/common.libsonnet`) and Jinja2 templates in `configs/`:
  vMX `conf_file`, Linux `user_data_file` / `network_config_file`.
- vars files: one key per line, trailing commas (see `topology/sp/vars/BB1.jsonnet`).
- Shared YAML parts go in top-level `x-*` keys as anchors (`x-vmx: &vmx` … `<<: *vmx`); vlab ignores `x-*` keys.
- p2p link networks are named `<A>_<B>` after the two devices; bridge names (= network names) must fit 15 chars.
- Linux guest NICs are `eth0`, `eth1`, … (netplan `set-name`, matched by MAC), keyed the same way in vars.
- vMX RE SMBIOS is fixed (`vmx_re_sysinfo(slot)`); never put device names in it (dashes broke Junos).
- Device `id` (1-99) is unique per lab: it drives MACs (`ca:ff:ee:<id>:…`) and console ports (6000 + id*10 + n).
- `topology/` is user data. When changing a topology, keep its diagram (`topology/topology.drawio`), topology file
  and vars files consistent with each other. After a code change, check that `topology/test.yaml` and
  `topology/test.jsonnet` still load and render, and that the two stay equivalent.

## Tests

- Tests never depend on `topology/`: test-only specs live in `tests/topologies/`.
- No real host access: libvirt's `test:///default` driver, temp folders, `FakeHost` (`tests/conftest.py`) recording
  commands, an in-process asyncssh server for `vlab.ssh`.
- Add or update tests with every behavior change.

## Git

- Branch off `main` for each change (`git switch -c <topic> main`), commit, push the branch; merge into `main`
  as a squash/fast-forward (PR on github.com, or fast-forward by hand when asked). Delete the branch afterwards.
  Old history before the squash: tag `develop-history`.
- Commit messages: `<area>: <summary>` (areas like `spec`, `vmx`, `vnet`, `cli`, `tests`, `sp`, `test topology`),
  optional bullet list in the body.
- Topology changes and code changes go in separate commits; code first if the topology depends on it.
- Pushing to `main` and force-pushing only when the user says so. `gh` is not installed.

## Working with the user

- Pre-approved: any change and commit in this repo, any libvirt command (virsh/libvirt API), any write in
  `/var/lib/vlab`. Everything else that changes the system (apt, systemctl, sudo outside libvirt, files outside
  the repo and `/var/lib/vlab`, `~/.ssh`, global config) needs explicit permission: show the exact commands first;
  a "yes" covers only the listed commands. Read-only commands are always fine.
- Shell snippets in notes/docs (e.g. VLAB.md): one command per line, never chained with `;`; in `apt install` one
  package per line with `\` continuation. Keep notes compact.
- Running commands from the notes step by step: run one whole `# comment` subsection at a time, show the output,
  then ask before the next subsection.
- SSH from Claude's shell (lab VMs, `git push`, `vlab --host`) needs the user's forwarded agent:
  `SSH_AUTH_SOCK=$HOME/.ssh/ssh_auth_sock`. It works only while the user has an SSH login to the host.
  Lab host names are in `~/.ssh/config.d/vlab-sp`.
- Deploying labs: mind IP clashes on `mgmt-1` (the test topology and sp use the same addresses); vMX needs a few
  minutes after start before its FPC is online.
