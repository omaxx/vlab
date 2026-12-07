"""vlab.ssh against an in-process asyncssh server on 127.0.0.1 (real shell for commands, real Unix sockets)."""

import asyncio
import os
import socket
import threading

import pytest

from vlab.ssh import SSH, SSHError, SyncSSH, asyncssh


class Server(asyncssh.SSHServer):
    def unix_connection_requested(self, dest_path):
        return True  # allow direct-streamlocal: connect to dest_path


async def run_shell(process):
    """Run the client's command in a real shell, like sshd."""
    r = await asyncio.create_subprocess_shell(
        process.command, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    out, err = await r.communicate((await process.stdin.read()).encode())
    process.stdout.write(out.decode())
    process.stderr.write(err.decode())
    process.exit(r.returncode)


@pytest.fixture
def server(tmp_path):
    """Start a server in its own thread; yield (port, connect options for the client)."""
    host_key = asyncssh.generate_private_key("ssh-ed25519")
    client_key = asyncssh.generate_private_key("ssh-ed25519")
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()

    async def start():
        return await asyncssh.create_server(
            Server, "127.0.0.1", 0, server_host_keys=[host_key],
            authorized_client_keys=asyncssh.import_authorized_keys(client_key.export_public_key().decode()),
            process_factory=run_shell,
        )

    srv = asyncio.run_coroutine_threadsafe(start(), loop).result()
    port = srv.sockets[0].getsockname()[1]
    known = asyncssh.import_known_hosts(f"[127.0.0.1]:{port} {host_key.export_public_key().decode()}")
    options = {"known_hosts": known, "client_keys": [client_key], "config": [], "agent_path": None}
    yield port, options
    srv.close()
    loop.call_soon_threadsafe(loop.stop)


def unix_echo_server(path):
    """Unix socket echoing one line back upper-cased; returns the listening socket."""
    s = socket.socket(socket.AF_UNIX)
    s.bind(path)
    s.listen()

    def serve():
        while True:
            try:
                c, _ = s.accept()
            except OSError:
                return
            with c:
                c.sendall(c.recv(1024).upper())

    threading.Thread(target=serve, daemon=True).start()
    return s


def test_run(server):
    port, options = server

    async def main():
        ssh = await SSH.connect(f"127.0.0.1:{port}", **options)
        try:
            r = await ssh.run(["printf", "%s|", "a b", "$HOME", "x;y", "it's"])
            assert (r.returncode, r.stdout, r.stderr) == (0, "a b|$HOME|x;y|it's|", "")  # quoted, no expansion
            r = await ssh.run(["tee", "/dev/stderr"], input="data\n")
            assert (r.stdout, r.stderr) == ("data\n", "data\n")
            r = await ssh.run(["sh", "-c", "exit 3"])
            assert r.returncode == 3 and r.args == ["sh", "-c", "exit 3"]
        finally:
            await ssh.close()

    asyncio.run(main())


def test_parallel_connections(server):
    port, options = server

    async def main():
        conns = await asyncio.gather(*(SSH.connect(f"127.0.0.1:{port}", **options) for _ in range(3)))
        try:
            rs = await asyncio.gather(*(c.run(["echo", str(i)]) for i, c in enumerate(conns)))
            assert [r.stdout for r in rs] == ["0\n", "1\n", "2\n"]
        finally:
            await asyncio.gather(*(c.close() for c in conns))

    asyncio.run(main())


def test_sync_run_and_forward_unix(server, tmp_path):
    port, options = server
    remote = unix_echo_server(str(tmp_path / "remote.sock"))
    ssh = SyncSSH(f"127.0.0.1:{port}", **options)
    try:
        r = ssh.run(["cat"], input="x")
        assert (r.args, r.returncode, r.stdout, r.stderr) == (["cat"], 0, "x", "")
        local = str(tmp_path / "local.sock")
        ssh.forward_unix(local, str(tmp_path / "remote.sock"))
        for msg in (b"hello", b"again"):  # one SSH channel per local connection
            with socket.socket(socket.AF_UNIX) as c:
                c.connect(local)
                c.sendall(msg)
                assert c.recv(1024) == msg.upper()
    finally:
        ssh.close()
        remote.close()
    assert not any(t.name.startswith("ssh 127.0.0.1") for t in threading.enumerate())  # loop thread stopped


def test_connect_errors(server):
    port, options = server
    with pytest.raises(SSHError, match=f"127.0.0.1:{port}: ssh: .*not trusted"):
        SyncSSH(f"127.0.0.1:{port}", **{**options, "known_hosts": asyncssh.import_known_hosts("")})
    with pytest.raises(SSHError, match="127.0.0.1:1: ssh:"):
        SyncSSH("127.0.0.1:1", **options)  # nothing listens on port 1


def test_split_target_user(server):
    port, options = server
    ssh = SyncSSH(f"{os.environ.get('USER', 'u')}@127.0.0.1:{port}", **options)
    try:
        assert ssh.run(["true"]).returncode == 0
    finally:
        ssh.close()
