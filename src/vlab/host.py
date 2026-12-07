from dataclasses import dataclass, field
import re
import shutil
import subprocess
import tempfile
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .ssh import SyncSSH

VAR = re.compile(r"\$(?:(\w+)|\{(\w+)\})")


@dataclass
class Host:
    """Host (hypervisor) running the VMs.

    Every operation is a separate process started via run(): local, or over SSH for a remote host.
    Remote host: one SSH connection (opened on first use, closed by close()) carries both the commands
    and libvirt (remote libvirt socket forwarded to a local one).
    Paths may start with "~", expanded to $HOME of the host; expand_vars() substitutes $VAR from the host env.
    """

    remote: str | None = None  # [user@]host[:port] or ~/.ssh/config alias; None = local host
    vm_path: str = "/var/lib/vlab"
    uri: str | None = None  # libvirt URI override, e.g. "test:///default"
    _env: dict[str, str] = field(default_factory=dict, init=False, repr=False, compare=False)
    _ssh: "SyncSSH | None" = field(default=None, init=False, repr=False, compare=False)
    _libvirt_sock: str | None = field(default=None, init=False, repr=False, compare=False)

    REMOTE_LIBVIRT_SOCK = "/var/run/libvirt/libvirt-sock"

    @property
    def libvirt_uri(self) -> str:
        if self.uri:
            return self.uri
        if self.remote is None:
            return "qemu:///system"
        if self._libvirt_sock is None:
            d = tempfile.mkdtemp(prefix="vlab-")  # private dir (0700)
            try:
                self.ssh.forward_unix(f"{d}/libvirt.sock", self.REMOTE_LIBVIRT_SOCK)
            except BaseException:
                shutil.rmtree(d, ignore_errors=True)
                raise
            self._libvirt_sock = f"{d}/libvirt.sock"
        return f"qemu+unix:///system?socket={self._libvirt_sock}"

    @property
    def ssh(self) -> "SyncSSH":
        """SSH connection to the remote host, opened on first use."""
        if self.remote is None:
            raise ValueError("local host has no SSH connection")
        if self._ssh is None:
            from .ssh import SyncSSH  # asyncssh only needed for remote hosts

            self._ssh = SyncSSH(self.remote)
        return self._ssh

    def close(self) -> None:
        """Close the SSH connection (and libvirt socket forwarding) of a remote host; no-op otherwise."""
        if self._ssh is not None:
            self._ssh.close()
            self._ssh = None
        if self._libvirt_sock is not None:
            shutil.rmtree(self._libvirt_sock.rsplit("/", 1)[0], ignore_errors=True)
            self._libvirt_sock = None

    def __str__(self) -> str:
        return self.remote or "localhost"

    @property
    def images_dir(self) -> str:
        return f"{self.vm_path}/images"

    def vm_dir(self, name: str) -> str:
        return f"{self.vm_path}/vms/{name}"

    def _proc(self, cmd: tuple[str, ...], input: str | None, check: bool) -> subprocess.CompletedProcess[str]:
        if self.remote is None:
            return subprocess.run(cmd, input=input, capture_output=True, text=True, check=check)
        r = self.ssh.run(cmd, input)
        if check:
            r.check_returncode()
        return r

    def run(self, *cmd: str, input: str | None = None) -> str:
        """Run command, return stdout; raise CalledProcessError on non-zero exit."""
        return self._proc(cmd, input, check=True).stdout

    def getenv(self, name: str) -> str:
        """Environment variable of the host (fetched once per name); KeyError if not set."""
        if name not in self._env:
            r = self._proc(("printenv", name), None, check=False)
            if r.returncode != 0:
                raise KeyError(f"{self}: ${name} not set")
            self._env[name] = r.stdout.strip()
        return self._env[name]

    @property
    def home(self) -> str:
        return self.getenv("HOME")

    def expand_vars(self, text: str) -> str:
        """$VAR / ${VAR} -> host environment value."""
        return VAR.sub(lambda m: self.getenv(m[1] or m[2]), text)

    def expand(self, path: str) -> str:
        """~ or ~/... -> $HOME of the host (no shell runs commands, so nothing else expands it)."""
        return self.home + path[1:] if path == "~" or path.startswith("~/") else path

    def exists(self, path: str) -> bool:
        return self._proc(("test", "-e", self.expand(path)), None, check=False).returncode == 0

    def mkdir(self, path: str) -> None:
        self.run("mkdir", "-p", self.expand(path))

    def cp(self, src: str, dst: str) -> None:
        self.run("cp", self.expand(src), self.expand(dst))

    def cow(self, base: str, dst: str, backing_format: str = "qcow2") -> None:
        """Create qcow2 overlay dst backed by base (qcow2 or raw; base must stay unchanged)."""
        self.run("qemu-img", "create", "-f", "qcow2", "-F", backing_format, "-b", self.expand(base), self.expand(dst))

    def resize(self, path: str, size: str) -> None:
        """Grow disk image, size e.g. "20G"."""
        self.run("qemu-img", "resize", self.expand(path), size)

    def mktemp_dir(self) -> str:
        """New empty temporary directory on host; caller removes it."""
        return self.run("mktemp", "-d").strip()

    def read(self, path: str) -> str:
        return self.run("cat", self.expand(path))

    def write(self, path: str, content: str) -> None:
        self.run("tee", self.expand(path), input=content)

    def rm(self, path: str) -> None:
        """Remove file or directory tree."""
        self.run("rm", "-r", self.expand(path))

    def seed_iso(self, iso: str, user_data: str, meta_data: str, network_config: str | None = None) -> None:
        """Build cloud-init NoCloud seed iso from existing files."""
        net = ("-N", self.expand(network_config)) if network_config else ()
        self.run("cloud-localds", *net, self.expand(iso), self.expand(user_data), self.expand(meta_data))
