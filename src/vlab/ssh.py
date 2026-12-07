"""SSH connection (asyncssh): run commands and forward Unix sockets over one connection.

`SSH` is async and knows nothing about vlab: several connections can run in parallel in one event loop
(`asyncio.gather`). `SyncSSH` lets sync code (vlab Host) use one `SSH` through an event loop in a
background thread; the thread keeps forwarding running while the caller blocks (e.g. in libvirt).

Connection settings come from ~/.ssh/config (Include supported) and the ssh agent; the host key must be
in ~/.ssh/known_hosts.
"""

import asyncio
from collections.abc import Coroutine, Sequence
import shlex
import subprocess
import threading
from typing import Any, TypeVar
import warnings

with warnings.catch_warnings():  # cryptography: DSA deprecation, raised on import of asyncssh
    warnings.simplefilter("ignore", DeprecationWarning)
    from cryptography.utils import CryptographyDeprecationWarning

    warnings.simplefilter("ignore", CryptographyDeprecationWarning)
    import asyncssh

T = TypeVar("T")


class SSHError(Exception):
    """Connection to the remote host failed (not a failed remote command)."""


class SSH:
    """One SSH connection; create with `await SSH.connect(target)`."""

    def __init__(self, target: str, conn: asyncssh.SSHClientConnection):
        self.target = target
        self._conn = conn
        self._listeners: list[asyncssh.SSHListener] = []

    @classmethod
    async def connect(cls, target: str, **options: Any) -> "SSH":
        """target: [user@]host[:port] or ~/.ssh/config alias; options: extra asyncssh.connect() arguments."""
        user, _, host = target.rpartition("@")
        host, port = _split_port(host)
        kw: dict[str, Any] = {"username": user} if user else {}
        if port is not None:
            kw["port"] = port
        try:
            conn = await asyncssh.connect(host, **kw, **options)
        except (OSError, asyncssh.Error) as e:
            raise SSHError(f"{target}: ssh: {e}") from e
        return cls(target, conn)

    async def run(self, argv: Sequence[str], input: str | None = None) -> subprocess.CompletedProcess[str]:
        """Run argv (quoted for the remote shell), stdin = input; returns rc/stdout/stderr like subprocess.run.

        stdin always gets EOF (asyncssh run() sends none for empty input, so `cat`/`tee` would wait forever).
        """
        try:
            async with await self._conn.create_process(shlex.join(argv)) as p:
                if input:
                    p.stdin.write(input)
                p.stdin.write_eof()
                stdout, stderr = await p.communicate()
                rc = p.exit_status
        except (OSError, asyncssh.Error) as e:
            raise SSHError(f"{self.target}: ssh: {e}") from e
        rc = rc if rc is not None else 255  # None: killed by signal / channel closed
        return subprocess.CompletedProcess(list(argv), rc, _text(stdout), _text(stderr))

    async def forward_unix(self, local_path: str, remote_path: str) -> None:
        """Listen on local Unix socket local_path; each connection goes to remote_path on the remote host."""
        try:
            self._listeners.append(await self._conn.forward_local_path(local_path, remote_path))
        except (OSError, asyncssh.Error) as e:
            raise SSHError(f"{self.target}: ssh forward {local_path} -> {remote_path}: {e}") from e

    async def close(self) -> None:
        for listener in self._listeners:
            listener.close()
        self._listeners.clear()
        self._conn.close()
        await self._conn.wait_closed()


class SyncSSH:
    """Sync wrapper of one SSH connection: event loop in a daemon thread, calls wait for their result."""

    def __init__(self, target: str, **options: Any):
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, name=f"ssh {target}", daemon=True)
        self._thread.start()
        try:
            self._ssh = self._call(SSH.connect(target, **options))
        except BaseException:
            self._stop_loop()
            raise

    def _call(self, coro: Coroutine[Any, Any, T]) -> T:
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result()

    def run(self, argv: Sequence[str], input: str | None = None) -> subprocess.CompletedProcess[str]:
        return self._call(self._ssh.run(argv, input))

    def forward_unix(self, local_path: str, remote_path: str) -> None:
        self._call(self._ssh.forward_unix(local_path, remote_path))

    def close(self) -> None:
        try:
            self._call(self._ssh.close())
        finally:
            self._stop_loop()

    def _stop_loop(self) -> None:
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join()
        self._loop.close()


def _split_port(host: str) -> tuple[str, int | None]:
    """host:port -> (host, port); bare IPv6 or host -> (host, None)."""
    if host.count(":") == 1:
        name, port = host.split(":")
        if port.isdigit():
            return name, int(port)
    return host, None


def _text(data: str | bytes | None) -> str:
    if data is None:
        return ""
    return data.decode() if isinstance(data, bytes) else data
