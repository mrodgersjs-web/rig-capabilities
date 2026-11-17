import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from unittest import mock

SPEC = importlib.util.spec_from_file_location("recovery", Path(__file__).parents[1] / "autark-pilot-recovery.py")
recovery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recovery)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.directory = Path(self.temporary.name)
        self.directory.chmod(0o700)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            self.port = sock.getsockname()[1]
        self.write("server.cjs", "// synthetic approved fixture\n")
        self.write("start.cjs", "// synthetic wrapper fixture\n")
        self.write("token", "SYNTHETIC_TOKEN")
        self.write("account.json", json.dumps({"mission": recovery.MISSION, "accountId": "synthetic-account"}))
        self.write("routes.json", json.dumps({"port": self.port, "routes": {"aside-chatgpt-pool": {}}}))
        self.policy = {"mission": recovery.MISSION, "pilot_dir": str(self.directory), "port": self.port,
            "base_url": "http://127.0.0.1:" + str(self.port) + "/aside-chatgpt-pool/v1",
            "account_id": "synthetic-account", "node": str(Path(shutil.which("node")).resolve()),
            "server_sha256": recovery.hashlib.sha256((self.directory / "server.cjs").read_bytes()).hexdigest(),
            "wrapper_sha256": recovery.hashlib.sha256((self.directory / "start.cjs").read_bytes()).hexdigest()}
        self.account = {"id": "synthetic-account", "baseUrl": self.policy["base_url"], "enabled": True, "coolingUntil": 9999999999999}
        self.reader = mock.Mock(side_effect=lambda: dict(self.account))
        self.subject = recovery.Recovery(self.policy, self.reader)
        self.subject.listener_pid = mock.Mock(return_value=None)

    def tearDown(self):
        self.temporary.cleanup()

    def write(self, name, data):
        path = self.directory / name
        path.write_text(data)
        path.chmod(0o600)

    def test_absent_listener_recovers_without_changing_account_or_cooldown(self):
        before = dict(self.account)
        result = self.subject.inspect()
        self.assertEqual(result, {"state": "owned_listener_absent", "action": "recover", "cooling_until_preserved": 9999999999999})
        self.assertEqual(self.account, before)

    def test_disabled_account_is_an_operator_stop_not_a_crash(self):
        self.account["enabled"] = False
        self.assertEqual(self.subject.inspect(), {"state": "operator_disabled_account", "action": "exit_without_restart"})

    def test_changed_route_refuses_recovery(self):
        self.account["baseUrl"] = "http://127.0.0.1:18809/other/v1"
        with self.assertRaisesRegex(recovery.BoundaryError, "native_account_route_changed"):
            self.subject.inspect()

    def test_identity_timeout_fails_closed_before_any_account_or_launch_action(self):
        subject = recovery.Recovery(self.policy, self.reader)
        with mock.patch.object(recovery.subprocess, "run", side_effect=subprocess.TimeoutExpired('synthetic-lsof', 4)):
            with self.assertRaisesRegex(recovery.BoundaryError, "listener_identity_unavailable"):
                subject.inspect()
        self.reader.assert_not_called()

    def test_api_failure_cannot_be_treated_as_enabled_account(self):
        self.reader.side_effect = recovery.BoundaryError("native_account_read_unavailable")
        with self.assertRaisesRegex(recovery.BoundaryError, "native_account_read_unavailable"):
            self.subject.inspect()
        self.assertFalse((self.directory / 'recovery-state.json').exists())

    def test_foreign_live_listener_is_never_replaced(self):
        with mock.patch.object(self.subject, "listener_pid", return_value=1234):
            self.write("runtime.json", json.dumps({"pid": 5678}))
            with self.assertRaisesRegex(recovery.BoundaryError, "foreign_listener_no_action"):
                self.subject.inspect()
        self.reader.assert_not_called()

    def test_live_process_without_port_is_never_killed(self):
        self.write("runtime.json", json.dumps({"pid": os.getpid()}))
        with self.assertRaisesRegex(recovery.BoundaryError, "live_process_without_listener_no_restart"):
            self.subject.inspect()
        self.reader.assert_not_called()

    def test_corrupt_reviewed_source_blocks_restart(self):
        self.write("server.cjs", "corrupted fixture")
        with self.assertRaisesRegex(recovery.BoundaryError, "reviewed_source_changed"):
            self.subject.inspect()

    def test_symlinked_credential_is_refused(self):
        (self.directory / "token").unlink()
        (self.directory / "token").symlink_to(self.directory / "server.cjs")
        with self.assertRaisesRegex(recovery.BoundaryError, "private_file_ownership_or_mode"):
            recovery.Recovery(self.policy, self.reader)

    def test_world_readable_policy_files_are_refused(self):
        (self.directory / "routes.json").chmod(0o644)
        with self.assertRaisesRegex(recovery.BoundaryError, "private_file_ownership_or_mode"):
            recovery.Recovery(self.policy, self.reader)

    def test_shared_port_is_out_of_scope(self):
        self.policy["port"] = 18809
        with self.assertRaisesRegex(recovery.BoundaryError, "unsafe_port_scope"):
            recovery.Recovery(self.policy, self.reader)

    def test_duplicate_lock_does_not_replace_owner_state(self):
        lock = self.directory / "recovery.lock"
        with recovery.controller_lock(lock):
            with self.assertRaisesRegex(recovery.BoundaryError, "duplicate_controller"):
                with recovery.controller_lock(lock):
                    self.fail("duplicate lock acquired")
        with recovery.controller_lock(lock):
            pass

    def test_restart_budget_survives_new_controller_instance(self):
        self.subject.prepare_launch(1000)
        recovery.Recovery(self.policy, self.reader).prepare_launch(1001)
        with self.assertRaisesRegex(recovery.BoundaryError, "restart_budget_exhausted"):
            recovery.Recovery(self.policy, self.reader).prepare_launch(1002)
        self.assertEqual(recovery.private_json(self.directory / "recovery-state.json")["attempts"], [1000, 1001])

    def test_exec_keeps_duplicate_lock_until_process_exit(self):
        program = """import importlib.util,os,sys
s=importlib.util.spec_from_file_location('r',sys.argv[1]);r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
with r.controller_lock(sys.argv[2]) as fd:
 os.set_inheritable(fd,True)
 os.execv(sys.argv[3],[sys.argv[3],'-e',\"process.stdout.write('ready\\\\n');setTimeout(()=>{},10000)\"])
"""
        child = subprocess.Popen([os.sys.executable, "-c", program, str(Path(SPEC.origin)), str(self.directory / "recovery.lock"), self.policy["node"]], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            # The marker may contain a literal escaped newline; read the fixed prefix.
            self.assertEqual(child.stdout.read(5), "ready")
            with self.assertRaisesRegex(recovery.BoundaryError, "duplicate_controller"):
                with recovery.controller_lock(self.directory / "recovery.lock"):
                    self.fail("exec lost ownership lock")
        finally:
            child.terminate()
            child.wait(timeout=5)
            child.stdout.close()
            child.stderr.close()
        with recovery.controller_lock(self.directory / "recovery.lock"):
            pass


if __name__ == "__main__":
    unittest.main()
