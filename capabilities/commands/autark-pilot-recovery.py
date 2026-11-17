#!/usr/bin/env python3
"""Fail-closed, read-only adoption and bounded crash recovery for one Autark pilot."""

import argparse
import contextlib
import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import shlex
import signal
import socket
import stat
import subprocess
import time
import urllib.request

MISSION = "AR-RIG-20261116-01"
PILOT = Path.home() / ".rig/autark-model-mirror/pilots" / MISSION
WF = "/Users/rig128gb/Library/Application Support/Autark/bin/wf"


class BoundaryError(Exception):
    pass


def private_bytes(path):
    path = Path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise BoundaryError("private_file_ownership_or_mode")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        after = os.fstat(descriptor)
        if (after.st_dev, after.st_ino) != (info.st_dev, info.st_ino):
            raise BoundaryError("file_changed_during_open")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            return stream.read()
    finally:
        os.close(descriptor)


def private_json(path):
    return json.loads(private_bytes(path))


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name + "." + str(os.getpid()) + ".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "w") as stream:
            json.dump(value, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


@contextlib.contextmanager
def controller_lock(path):
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(descriptor)
        if info.st_uid != os.getuid() or info.st_mode & 0o077 or not stat.S_ISREG(info.st_mode):
            raise BoundaryError("unsafe_lock_file")
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise BoundaryError("duplicate_controller")
        yield descriptor
    finally:
        os.close(descriptor)


def launch_budget(attempts, now, limit=2, window=900):
    recent = [value for value in attempts if isinstance(value, (int, float))
              and not isinstance(value, bool) and math.isfinite(value) and value > now - window]
    return len(recent) < limit, recent


class Recovery:
    def __init__(self, policy, account_reader=None):
        required = {"mission", "pilot_dir", "account_id", "port", "base_url", "node", "server_sha256", "wrapper_sha256"}
        if not isinstance(policy, dict) or not required.issubset(policy):
            raise BoundaryError("invalid_policy_shape")
        self.policy = policy
        self.directory = Path(policy["pilot_dir"])
        self.account_reader = account_reader or self.native_account
        self.check_files()

    def check_files(self):
        info = self.directory.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise BoundaryError("unsafe_pilot_directory")
        if self.policy.get("mission") != MISSION:
            raise BoundaryError("wrong_mission")
        port = self.policy.get("port")
        if type(port) is not int or not 1 <= port <= 65535 or port == 18809:
            raise BoundaryError("unsafe_port_scope")
        if self.policy["base_url"] != "http://127.0.0.1:" + str(port) + "/aside-chatgpt-pool/v1":
            raise BoundaryError("unsafe_endpoint_scope")
        for name, key in [("server.cjs", "server_sha256"), ("start.cjs", "wrapper_sha256")]:
            if hashlib.sha256(private_bytes(self.directory / name)).hexdigest() != self.policy[key]:
                raise BoundaryError("reviewed_source_changed:" + name)
        config = private_json(self.directory / "routes.json")
        account = private_json(self.directory / "account.json")
        if config["port"] != self.policy["port"] or account != {"mission": MISSION, "accountId": self.policy["account_id"]}:
            raise BoundaryError("scope_binding_changed")
        if set(config["routes"]) != {"aside-chatgpt-pool"}:
            raise BoundaryError("unexpected_route")
        private_bytes(self.directory / "token")
        if not Path(self.policy["node"]).is_file():
            raise BoundaryError("node_missing")

    def native_account(self):
        if subprocess.run(["/usr/bin/pgrep", "-x", "Autark"], capture_output=True).returncode:
            raise BoundaryError("autark_not_running")
        try:
            result = subprocess.run([WF, "--json", "call", "accounts.list", "{}"],
                                    capture_output=True, text=True, timeout=8)
        except subprocess.TimeoutExpired:
            raise BoundaryError("native_account_read_unavailable")
        if result.returncode:
            raise BoundaryError("native_account_read_unavailable")
        rows = json.loads(result.stdout)
        if not isinstance(rows, list):
            raise BoundaryError("native_account_read_invalid")
        found = [row for row in rows if isinstance(row, dict) and row.get("id") == self.policy["account_id"]]
        if len(found) != 1:
            raise BoundaryError("native_account_missing")
        return found[0]

    def listener_pid(self):
        try:
            result = subprocess.run(["/usr/sbin/lsof", "-nP", "-t", "-iTCP:" + str(self.policy["port"]),
                                     "-sTCP:LISTEN"], capture_output=True, text=True, timeout=4)
        except subprocess.TimeoutExpired:
            raise BoundaryError("listener_identity_unavailable")
        if result.returncode not in (0, 1):
            raise BoundaryError("listener_identity_unavailable")
        values = set(result.stdout.split())
        if len(values) > 1:
            raise BoundaryError("ambiguous_listener")
        return int(next(iter(values))) if values else None

    def owned_pid(self, pid):
        result = subprocess.run(["/bin/ps", "-p", str(pid), "-o", "command="],
                                capture_output=True, text=True, timeout=4)
        try:
            arguments = shlex.split(result.stdout.strip())
        except ValueError:
            return False
        return (len(arguments) == 2 and arguments[1] == str(self.directory / "start.cjs")
                and Path(arguments[0]).name == Path(self.policy["node"]).name)

    def inspect(self):
        self.check_files()
        pid = self.listener_pid()
        if pid is not None:
            metadata = private_json(self.directory / "runtime.json")
            if metadata.get("pid") != pid or not self.owned_pid(pid):
                raise BoundaryError("foreign_listener_no_action")
            token = private_bytes(self.directory / "token").decode().strip()
            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *args):
                    return None
            request = urllib.request.Request(self.policy["base_url"].removesuffix("/v1") + "/health",
                                             headers={"Authorization": "Bearer " + token})
            with urllib.request.build_opener(NoRedirect()).open(request, timeout=3) as response:
                if response.status != 200:
                    raise BoundaryError("live_listener_unhealthy_no_restart")
            return {"state": "healthy_owned_listener", "pid": pid, "action": "observe_only"}
        try:
            metadata = private_json(self.directory / "runtime.json")
            old_pid = metadata.get("pid")
            if isinstance(old_pid, int):
                try:
                    os.kill(old_pid, 0)
                except ProcessLookupError:
                    pass
                else:
                    raise BoundaryError("live_process_without_listener_no_restart")
        except FileNotFoundError:
            pass
        account = self.account_reader()
        if not isinstance(account, dict):
            raise BoundaryError("native_account_read_invalid")
        if account.get("id") != self.policy["account_id"] or account.get("baseUrl", "").rstrip("/") != self.policy["base_url"]:
            raise BoundaryError("native_account_route_changed")
        if account.get("enabled") is not True:
            return {"state": "operator_disabled_account", "action": "exit_without_restart"}
        return {"state": "owned_listener_absent", "action": "recover",
                "cooling_until_preserved": account.get("coolingUntil")}

    def prepare_launch(self, now):
        self.check_files()
        state_path = self.directory / "recovery-state.json"
        try:
            previous = private_json(state_path)
        except FileNotFoundError:
            previous = {}
        allowed, attempts = launch_budget(previous.get("attempts", []), now)
        if not allowed:
            raise BoundaryError("restart_budget_exhausted")
        atomic_json(state_path, {"mission": MISSION, "attempts": attempts + [now],
                                "last_action": "launch_prepared", "source_binding": self.policy["wrapper_sha256"]})
        return [self.policy["node"], str(self.directory / "start.cjs")]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["status", "supervise"])
    parser.add_argument("--policy", type=Path, default=PILOT / "recovery-policy.json")
    args = parser.parse_args()
    try:
        recovery = Recovery(private_json(args.policy))
        if args.command == "status":
            print(json.dumps(recovery.inspect()))
            return 0
        with controller_lock(recovery.directory / "recovery.lock") as descriptor:
            signal.signal(signal.SIGTERM, lambda *_: raise_exit())
            signal.signal(signal.SIGINT, lambda *_: raise_exit())
            while True:
                try:
                    state = recovery.inspect()
                    atomic_json(recovery.directory / "recovery-observation.json", {
                        **state, "controller_pid": os.getpid(),
                        "observed_at": datetime.datetime.now(datetime.timezone.utc).isoformat()})
                    if state["action"] == "exit_without_restart":
                        return 0
                    if state["action"] == "recover":
                        command = recovery.prepare_launch(time.time())
                        os.set_inheritable(descriptor, True)
                        os.execve(command[0], command, os.environ.copy())
                except BoundaryError as error:
                    atomic_json(recovery.directory / "recovery-observation.json", {
                        "state": str(error), "action": "no_mutation", "controller_pid": os.getpid()})
                    if str(error) not in ("autark_not_running", "native_account_read_unavailable"):
                        return 0
                time.sleep(30)
    except (BoundaryError, OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(json.dumps({"state": str(error) if isinstance(error, BoundaryError) else type(error).__name__,
                          "action": "no_mutation"}))
        return 0 if args.command == "supervise" else 2


def raise_exit():
    raise SystemExit(0)


if __name__ == "__main__":
    raise SystemExit(main())
