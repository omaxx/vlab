import json

import pytest
import yaml

from vlab.spec import Linux, Port
from vlab.virt import DHCPHost, Disk, Interface

from conftest import FakeHost

VM_DIR = "/var/lib/vlab/vms/r3"


def make(**kw) -> Linux:
    return Linux(
        name="r3",
        id=3,
        user="$USER",
        ports=[
            Port("mgmt-1", "172.255.1.3/24", gateway="172.255.1.254", dns=["172.255.1.254"]),
            Port("p2p-1", "192.168.1.3/24"),
            Port(bridge="br0"),
        ],
        **kw,
    )


def test_mac():
    assert make().mac(1) == "ca:ff:ee:03:00:01"
    assert Linux(name="x", id=12, user="u").mac(3) == "ca:ff:ee:12:00:03"


def test_one_vm_named_like_node():
    (vm,) = make(vcpus=2, memory=2048).vms()
    assert (vm.name, vm.device, vm.vcpus, vm.memory) == ("r3", "r3", 2, 2048)
    assert [(i.type, i.source, i.mac) for i in vm.interfaces] == [
        ("network", "mgmt-1", "ca:ff:ee:03:00:01"),
        ("network", "p2p-1", "ca:ff:ee:03:00:02"),
        ("bridge", "br0", "ca:ff:ee:03:00:03"),
    ]
    assert vm.disks == [
        Disk("r3.qcow2", "vda"),
        Disk("seed.iso", "sda", format="raw", bus="sata", device="cdrom"),
    ]
    assert make().vnets() == []


def test_port_nic_options():
    d = Linux(name="r4", id=4, user="u", ports=[
        Port(network="mgmt-1", target="r4-p1", model="e1000"),
        Port(udp="127.0.0.1:10002", local="127.0.0.1:10001"),
    ])
    (vm,) = d.vms()
    assert vm.interfaces == [
        Interface("network", "mgmt-1", target="r4-p1", mac="ca:ff:ee:04:00:01", model="e1000"),
        Interface("udp", "127.0.0.1:10002", local="127.0.0.1:10001", mac="ca:ff:ee:04:00:02"),
    ]


@pytest.mark.parametrize("port", [Port(), Port(network="a", bridge="b"), Port(bridge="b", udp="1.2.3.4:5"), Port(network="a", p2p="b")])
def test_port_needs_exactly_one_source(port):
    with pytest.raises(ValueError, match="exactly one"):
        Linux(name="x", id=1, user="u", ports=[port]).vms()


def test_meta_data_is_yaml():
    assert yaml.safe_load(make().meta_data()) == {"instance-id": "r3", "local-hostname": "r3"}


def test_user_data():
    text = make().user_data("alice", ["ssh-ed25519 AAAA key: with colon"])
    assert text.startswith("#cloud-config\n")
    user = yaml.safe_load(text)["users"][0]
    assert user["name"] == "alice"
    assert user["sudo"] == "ALL=(ALL) NOPASSWD:ALL"
    assert user["ssh_authorized_keys"] == ["ssh-ed25519 AAAA key: with colon"]
    cfg = yaml.safe_load(text)
    assert cfg["packages"] == ["qemu-guest-agent"]
    assert cfg["runcmd"] == [["systemctl", "start", "qemu-guest-agent"]]


def test_network_config():
    eth = yaml.safe_load(make().network_config())["ethernets"]
    assert eth["port1"] == {
        "match": {"macaddress": "ca:ff:ee:03:00:01"},
        "addresses": ["172.255.1.3/24"],
        "routes": [{"to": "default", "via": "172.255.1.254"}],
        "nameservers": {"addresses": ["172.255.1.254"]},
    }
    assert eth["port2"] == {"match": {"macaddress": "ca:ff:ee:03:00:02"}, "addresses": ["192.168.1.3/24"]}
    assert eth["port3"] == {"match": {"macaddress": "ca:ff:ee:03:00:03"}}


def test_all_ssh_keys():
    host = FakeHost(files={"/k/a.pub": "key-a\n", "/k/auth": "# comment\nkey-b\n\nkey-c\n"})
    d = make(ssh_keys=["key-inline"], ssh_key_files=["/k/a.pub", "/k/auth"])
    assert d.all_ssh_keys(host) == ["key-inline", "key-a", "key-b", "key-c"]


NEW_FILES = [
    ("qemu-img", "create", "-f", "qcow2", "-F", "qcow2",
     "-b", "/var/lib/vlab/images/linux/debian-13-genericcloud-amd64.qcow2", f"{VM_DIR}/r3.qcow2"),
    ("tee", f"{VM_DIR}/meta-data"),
    ("tee", f"{VM_DIR}/user-data"),
    ("tee", f"{VM_DIR}/network-config"),
    ("cloud-localds", "-N", f"{VM_DIR}/network-config", f"{VM_DIR}/seed.iso", f"{VM_DIR}/user-data", f"{VM_DIR}/meta-data"),
]


def test_prepare_new():
    host = FakeHost(files={"/k/a.pub": "key-a\n"})
    d = make(ssh_key_files=["/k/a.pub"])
    d.prepare(host, overwrite=False)
    assert host.commands() == [
        ("test", "-e", VM_DIR), ("printenv", "USER"), ("cat", "/k/a.pub"), ("mkdir", "-p", VM_DIR), *NEW_FILES,
    ]
    written = {cmd[1]: inp for cmd, inp in host.calls if cmd[0] == "tee"}
    user = yaml.safe_load(written[f"{VM_DIR}/user-data"])["users"][0]
    assert (user["name"], user["ssh_authorized_keys"]) == ("test", ["key-a"])  # $USER of the host
    assert written[f"{VM_DIR}/network-config"] == d.network_config()


def test_prepare_existing_kept():
    host = FakeHost(existing={VM_DIR})
    make().prepare(host, overwrite=False)
    assert host.commands() == [("test", "-e", VM_DIR)]


def test_prepare_existing_overwritten():
    host = FakeHost(existing={VM_DIR}, files={"/k/a.pub": "key-a\n"})
    make(ssh_key_files=["/k/a.pub"]).prepare(host, overwrite=True)
    assert host.commands() == [
        ("test", "-e", VM_DIR), ("printenv", "USER"), ("cat", "/k/a.pub"), ("rm", "-r", VM_DIR),
        ("mkdir", "-p", VM_DIR), *NEW_FILES,
    ]


def test_prepare_unset_var_fails_before_changes():
    host = FakeHost(env={})
    with pytest.raises(KeyError, match=r"\$USER not set"):
        make().prepare(host, overwrite=False)
    assert host.commands() == [("test", "-e", VM_DIR), ("printenv", "USER")]


def test_literal_user():
    host = FakeHost()
    Linux(name="r3", id=3, user="bob").prepare(host, overwrite=False)
    assert ("printenv", "USER") not in host.commands()


def test_from_dict():
    d = Linux.from_dict({"name": "r5", "id": 5, "user": "u", "ports": [{"network": "mgmt-1"}, {"bridge": "br0"}]})
    assert d.ports == [Port("mgmt-1"), Port(bridge="br0")]
    assert (d.vcpus, d.memory, d.image) == (1, 4096, "debian-13-genericcloud-amd64.qcow2")
    assert json.loads(d.meta_data())["instance-id"] == "r5"


def test_dhcp_leases():
    d = Linux(name="r5", id=5, user="u", ports=[
        Port("mgmt-1", "172.255.1.5/24", dhcp=True),
        Port("p2p-1", "192.168.1.5/24"),
    ])
    assert d.dhcp_leases() == [("mgmt-1", DHCPHost("ca:ff:ee:05:00:01", "172.255.1.5", "r5"))]


@pytest.mark.parametrize("port", [Port("mgmt-1", dhcp=True), Port(bridge="br0", ip="10.0.0.1/24", dhcp=True)])
def test_dhcp_lease_needs_network_and_ip(port):
    with pytest.raises(ValueError, match="dhcp needs network and ip"):
        Linux(name="r5", id=5, user="u", ports=[port]).dhcp_leases()


def test_default_host_ifnames():
    d = Linux(name="vm-01", id=1, user="u", ports=[
        Port("mgmt-1"), Port(bridge="br0", target="custom"), Port(udp="1.1.1.1:2", local="1.1.1.1:1"),
    ])
    assert [i.target for i in d.vms()[0].interfaces] == ["vm-01-1", "custom", None]  # udp has no host ifname


def test_long_name_no_default_ifname():
    d = Linux(name="a-very-long-vm", id=1, user="u", ports=[Port("mgmt-1")])  # "a-very-long-vm-1" = 16 chars
    assert d.vms()[0].interfaces[0].target is None  # libvirt picks vnetN


def test_images_dir_per_type():
    from vlab.host import Host
    assert make().images_dir(Host()) == "/var/lib/vlab/images/linux"


def test_kw_only():
    with pytest.raises(TypeError):
        Linux("r3", 3, "u")  # type: ignore[misc]


def test_telnet_console_port():
    assert make().vms()[0].telnet_port == 6030  # id 3
    assert make(telnet=False).vms()[0].telnet_port is None


def test_static_routes():
    d = Linux(name="srv-1", id=1, user="u", ports=[
        Port("mgmt-1", "172.255.1.1/24", gateway="172.255.1.254"),
        Port("srv-1", "10.1.0.10/24", routes={"10.2.0.0/24": "10.1.0.1", "10.9.0.0/16": "10.1.0.2"}),
    ])
    eth = yaml.safe_load(d.network_config())["ethernets"]
    assert eth["port1"]["routes"] == [{"to": "default", "via": "172.255.1.254"}]
    assert eth["port2"]["routes"] == [{"to": "10.2.0.0/24", "via": "10.1.0.1"}, {"to": "10.9.0.0/16", "via": "10.1.0.2"}]


def test_p2p_port():
    d = Linux(name="srv-1", id=1, user="u", ports=[Port("mgmt-1"), Port(p2p="srv-1")])
    assert [(i.type, i.source) for i in d.vms()[0].interfaces] == [("network", "mgmt-1"), ("network", "srv-1")]
    from vlab.virt import VNet
    assert d.device_vnets() == [VNet("srv-1", devices=["srv-1"], mtu=9100)]  # mgmt-1 (network:) is not a device network



def write_templates(tmp_path, user_data="#cloud-config\nusers: [{name: {{ user_name }}}]\n"):
    (tmp_path / "configs").mkdir()
    (tmp_path / "configs/ud.j2").write_text(user_data)
    (tmp_path / "configs/nc.j2").write_text(
        "version: 2\nethernets:\n{% for p in device.ports %}  eth{{ loop.index0 }}:\n"
        "    match: {macaddress: '{{ device.mac(loop.index) }}'}\n"
        "    addresses: [{{ interfaces['eth%d' % loop.index0].ip }}]\n{% endfor %}")
    (tmp_path / "common.libsonnet").write_text("{ user_name: 'alice' }")
    (tmp_path / "s1.jsonnet").write_text(
        "(import 'common.libsonnet') + { interfaces: { eth0: { ip: '10.0.0.1/24' }, eth1: { ip: '10.0.1.1/24' } } }")


def make_templated(**kw) -> Linux:
    return Linux.from_dict({"type": "linux", "name": "r3", "id": 3, "vars_file": "s1.jsonnet",
                            "user_data_file": "ud.j2", "network_config_file": "nc.j2",
                            "ports": [{"network": "mgmt-1"}, {"p2p": "s1_r1"}], **kw})


def test_templates_rendered(tmp_path):
    write_templates(tmp_path)
    d = make_templated()
    d.resolve(str(tmp_path))
    assert yaml.safe_load(d.rendered_user_data) == {"users": [{"name": "alice"}]}
    assert yaml.safe_load(d.rendered_network_config)["ethernets"] == {
        "eth0": {"match": {"macaddress": "ca:ff:ee:03:00:01"}, "addresses": ["10.0.0.1/24"]},
        "eth1": {"match": {"macaddress": "ca:ff:ee:03:00:02"}, "addresses": ["10.0.1.1/24"]},
    }
    assert d.user is None and d.ports[0].ip is None  # vars are template input only
    host = FakeHost()
    d.prepare(host, overwrite=False)
    written = [inp for cmd, inp in host.calls if cmd[0] == "tee"]
    assert written[1:] == [d.rendered_user_data, d.rendered_network_config]  # after meta-data


@pytest.mark.parametrize("user_data, err", [
    ("users: []\n", "must start with #cloud-config"),
    ("#cloud-config\nusers: [\n", "not YAML"),
])
def test_template_errors(tmp_path, user_data, err):
    write_templates(tmp_path, user_data)
    with pytest.raises(ValueError, match=err):
        make_templated().resolve(str(tmp_path))


def test_prepare_requires_rendered_templates():
    with pytest.raises(ValueError, match="nc.j2: template not rendered"):
        Linux(name="x", id=1, user="u", network_config_file="nc.j2").prepare(FakeHost(), overwrite=False)


def test_prepare_requires_user():
    with pytest.raises(ValueError, match="user not set"):
        Linux(name="x", id=1).prepare(FakeHost(), overwrite=False)
