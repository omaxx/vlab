"""Host operations run real processes, confined to tmp_path."""

import os
import shutil
import subprocess

import pytest

from vlab.host import Host


@pytest.fixture
def host(tmp_path):
    return Host(vm_path=str(tmp_path))


def test_paths():
    n = Host()
    assert n.images_dir == "/var/lib/vlab/images"
    assert n.vm_dir("vm-01") == "/var/lib/vlab/vms/vm-01"


def test_mkdir_exists_rm(host, tmp_path):
    d = f"{tmp_path}/a/b"
    assert not host.exists(d)
    host.mkdir(d)
    host.mkdir(d)  # idempotent
    assert host.exists(d)
    host.rm(f"{tmp_path}/a")
    assert not host.exists(d)


def test_write_read_cp(host, tmp_path):
    src, dst = f"{tmp_path}/src", f"{tmp_path}/dst"
    content = "line 1\nquote ' \" $HOME `x`\n"
    host.write(src, content)
    assert host.read(src) == content
    host.cp(src, dst)
    assert host.read(dst) == content


def test_run_error(host):
    with pytest.raises(subprocess.CalledProcessError):
        host.read("/nonexistent/file")


@pytest.mark.skipif(not shutil.which("qemu-img"), reason="qemu-img not installed")
def test_cow_and_resize(host, tmp_path):
    base, overlay = f"{tmp_path}/base.qcow2", f"{tmp_path}/overlay.qcow2"
    host.run("qemu-img", "create", "-f", "qcow2", base, "1G")
    host.cow(base, overlay)
    info = host.run("qemu-img", "info", overlay)
    assert f"backing file: {base}" in info
    host.resize(overlay, "2G")
    assert "virtual size: 2 GiB" in host.run("qemu-img", "info", overlay)


@pytest.mark.skipif(not shutil.which("cloud-localds"), reason="cloud-localds not installed")
@pytest.mark.parametrize("with_net", [True, False])
def test_seed_iso(host, tmp_path, with_net):
    host.write(f"{tmp_path}/user-data", "#cloud-config\n{}\n")
    host.write(f"{tmp_path}/meta-data", "{}\n")
    host.write(f"{tmp_path}/network-config", "{\"version\": 2}\n")
    net = f"{tmp_path}/network-config" if with_net else None
    host.seed_iso(f"{tmp_path}/seed.iso", f"{tmp_path}/user-data", f"{tmp_path}/meta-data", net)
    assert host.exists(f"{tmp_path}/seed.iso")


class FakeSSH:
    """Stands in for vlab.ssh.SyncSSH: records runs and forwards."""

    def __init__(self, rc=0):
        self.rc, self.runs, self.forwards, self.closed = rc, [], [], False

    def run(self, argv, input=None):
        self.runs.append((tuple(argv), input))
        return subprocess.CompletedProcess(list(argv), self.rc, "out\n", "err\n")

    def forward_unix(self, local, remote):
        self.forwards.append((local, remote))

    def close(self):
        self.closed = True


def remote_host(ssh):
    h = Host(remote="lab1")
    h._ssh = ssh
    return h


def test_libvirt_uri():
    assert Host().libvirt_uri == "qemu:///system"
    assert Host(remote="lab1", uri="test:///default").libvirt_uri == "test:///default"
    assert str(Host()) == "localhost"
    assert str(Host(remote="maxim@lab1")) == "maxim@lab1"


def test_remote_libvirt_uri_forwards_socket_once():
    ssh = FakeSSH()
    h = remote_host(ssh)
    uri = h.libvirt_uri
    assert h.libvirt_uri == uri  # forwarded once
    sock = uri.removeprefix("qemu+unix:///system?socket=")
    assert ssh.forwards == [(sock, "/var/run/libvirt/libvirt-sock")]
    d = os.path.dirname(sock)
    assert os.path.isdir(d) and os.stat(d).st_mode & 0o077 == 0  # private
    h.close()
    assert ssh.closed and not os.path.exists(d) and h._ssh is None


def test_remote_run_goes_over_ssh():
    ssh = FakeSSH()
    h = remote_host(ssh)
    assert h.run("tee", "/a b", input="x") == "out\n"
    assert h.exists("/x")
    assert ssh.runs == [(("tee", "/a b"), "x"), (("test", "-e", "/x"), None)]


def test_remote_run_failure_raises():
    h = remote_host(FakeSSH(rc=2))
    with pytest.raises(subprocess.CalledProcessError) as e:
        h.run("false")
    assert e.value.stderr == "err\n"
    assert not h.exists("/x")  # check=False: no raise


def test_local_host_has_no_ssh():
    with pytest.raises(ValueError, match="no SSH"):
        Host().ssh
    Host().close()  # no-op


def test_expand_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    h = Host()
    assert h.expand("~") == str(tmp_path)
    assert h.expand("~/.ssh/k.pub") == f"{tmp_path}/.ssh/k.pub"
    assert h.expand("/abs/~/x") == "/abs/~/x"
    assert h.expand("~other/x") == "~other/x"  # other users' homes not supported
    h.mkdir("~/.ssh")
    h.write("~/.ssh/k.pub", "key\n")
    assert h.read("~/.ssh/k.pub") == "key\n"
    assert (tmp_path / ".ssh/k.pub").read_text() == "key\n"


def test_home_fetched_once_and_only_for_tilde():
    from conftest import FakeHost
    h = FakeHost(files={"/abs": "x"})
    h.read("/abs")
    assert h.commands() == [("cat", "/abs")]
    h.read("~/a")
    h.read("~/b")
    assert [c for c in h.commands() if c[0] == "printenv"] == [("printenv", "HOME")]


def test_expand_vars(monkeypatch):
    monkeypatch.setenv("VLAB_A", "alice")
    h = Host()
    assert h.expand_vars("$VLAB_A") == "alice"
    assert h.expand_vars("${VLAB_A}-x/$VLAB_A") == "alice-x/alice"
    assert h.expand_vars("plain") == "plain"
    monkeypatch.delenv("VLAB_UNSET", raising=False)
    import pytest
    with pytest.raises(KeyError, match="VLAB_UNSET"):
        h.expand_vars("$VLAB_UNSET")
