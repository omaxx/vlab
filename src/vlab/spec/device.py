from dataclasses import dataclass, field
import logging
from pathlib import Path
from typing import Any, ClassVar

import jinja2
from mashumaro import DataClassDictMixin
from mashumaro.config import BaseConfig
from mashumaro.types import Discriminator

from ..host import Host
from ..utils import load_file
from ..virt import VM, DHCPHost, VNet, attach_vnet, define_vm, delete_vms, set_dhcp_host, start_vms, stop_vms
from .port import Port

logger = logging.getLogger(__name__)

DEVICE_VNET_MTU = 9100  # MTU of device networks (p2p links, internal ones): jumbo frames between VMs


@dataclass(kw_only=True)
class Device(DataClassDictMixin):
    """Lab device: one or more VMs plus internal VNets. Each device type decides how its VMs are named.

    Every VM carries device=name and every internal VNet devices=[name] as libvirt metadata.
    Subclasses set `type`; Device.from_dict picks the subclass by the spec's `type:` field (required).
    Device config (guest side) goes in `vars`: inline map and/or `vars_file` (.yaml/.json/.jsonnet,
    relative to spec dir or absolute), loaded by resolve(); inline keys override the file's.
    """

    type: ClassVar[str]
    name: str
    id: int  # 1-99, unique per lab: used for MACs and console ports
    telnet: bool = True  # serial console as telnet on 127.0.0.1:<telnet_port(n)>; False = pty (virsh console)
    vars: dict[str, Any] = field(default_factory=dict)  # device config variables
    vars_file: str | None = None  # file with vars, merged under inline vars by resolve()

    class Config(BaseConfig):
        discriminator = Discriminator(field="type", include_subtypes=True)

    def telnet_port(self, n: int) -> int | None:
        """Console port of the device's VM n (0-9): 6000 + id*10 + n, None if telnet is off."""
        return 6000 + self.id * 10 + n if self.telnet else None

    def resolve(self, spec_dir: str) -> None:
        """Resolve files relative to the spec file (vars_file, config templates); called by load_device()."""
        if self.vars_file is not None:
            path = Path(self.vars_file) if Path(self.vars_file).is_absolute() else Path(spec_dir) / self.vars_file
            self.vars = {**{str(k): v for k, v in load_file(str(path)).items()}, **self.vars}

    def images_dir(self, host: Host) -> str:
        """Base images of this device type: <host.images_dir>/<type>."""
        return f"{host.images_dir}/{self.type}"

    def vms(self) -> list[VM]:
        raise NotImplementedError

    def vnets(self) -> list[VNet]:
        """Internal networks of this device (device networks: devices=[name])."""
        return []

    def all_ports(self) -> list[Port]:
        """Ports of the device spec (for p2p stub networks)."""
        return []

    def device_vnets(self) -> list[VNet]:
        """Device networks to attach on deploy: internal ones + p2p stubs of ports (default template)."""
        res = {v.name: v for v in self.vnets()}
        for p in self.all_ports():
            if p.p2p is not None and p.p2p not in res:
                res[p.p2p] = VNet(p.p2p, devices=[self.name], mtu=DEVICE_VNET_MTU)
        return list(res.values())

    def dhcp_leases(self) -> list[tuple[str, DHCPHost]]:
        """Fixed DHCP leases (network name, lease) registered on deploy; removed by delete_vms via MAC."""
        return []

    def prepare(self, host: Host, overwrite: bool) -> None:
        """Create VM files on host; keep existing ones unless overwrite."""

    def deploy(self, host: Host, overwrite: bool = False) -> None:
        """Attach device networks (create or join), prepare files, define VMs (not started), register DHCP leases."""
        for vnet in self.device_vnets():
            vnet.validate()  # fail before any change
        for vnet in self.device_vnets():
            attach_vnet(host, vnet, self.name)
        self.prepare(host, overwrite)
        for vm in self.vms():
            define_vm(host, vm)
        for network, lease in self.dhcp_leases():
            set_dhcp_host(host, network, lease)

    def start(self, host: Host) -> None:
        start_vms(host, *self.vm_names())

    def stop(self, host: Host) -> None:
        stop_vms(host, *self.vm_names())

    def delete(self, host: Host, keep_files: bool = False) -> None:
        delete(host, *self.vm_names(), keep_files=keep_files)

    def vm_names(self) -> list[str]:
        return [vm.name for vm in self.vms()]


def render_template(template: str, spec_dir: str, **context: Any) -> str:
    """Render Jinja2 template (name in <spec_dir>/configs/ or absolute path); undefined variables are errors."""
    path = Path(template) if Path(template).is_absolute() else Path(spec_dir) / "configs" / template
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(path.parent),
        undefined=jinja2.StrictUndefined,
        keep_trailing_newline=True,
        autoescape=False,
    )
    return env.get_template(path.name).render(**context)


def load_device(path: str) -> Device:
    """Device spec file (.yaml/.json/.jsonnet) -> Device subclass by `type:`, spec-relative files resolved."""
    device = Device.from_dict(load_file(path))
    device.resolve(str(Path(path).resolve().parent))
    return device


def delete(host: Host, *vm_names: str, keep_files: bool = False) -> None:
    """Delete VMs from libvirt and, unless keep_files, their folders on host."""
    delete_vms(host, *vm_names)
    if keep_files:
        return
    for name in vm_names:
        d = host.vm_dir(name)
        if host.exists(d):
            host.rm(d)
            logger.info("%s: VM `%s`: files deleted", host, name)
