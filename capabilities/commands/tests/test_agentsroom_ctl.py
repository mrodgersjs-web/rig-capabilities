#!/usr/bin/env python3
"""Targeted unit tests for capabilities/commands/agentsroom-ctl (AR-RIG-20261116-01).

Offline: the MCP/local-API transport is stubbed; every test names the defect it
regresses. Run: python3 -m unittest discover -s capabilities/commands/tests -v
"""

import importlib.machinery
import importlib.util
import io
import json
import os
import socket
import unittest
import urllib.error
from contextlib import redirect_stdout
from unittest import mock

UNIT_PATH = os.path.join(os.path.dirname(__file__), "..", "agentsroom-ctl")


def load_unit():
    loader = importlib.machinery.SourceFileLoader("agentsroom_ctl", os.path.abspath(UNIT_PATH))
    spec = importlib.util.spec_from_loader("agentsroom_ctl", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


ctl = load_unit()

PROJECT_ID = "proj-1794869849823-9nubcx"
PROJECT_PATH = "/Users/rig128gb/Developer/rig-capabilities"
MCP_URL = "http://127.0.0.1:63231/mcp/app?AR_PROJECT_ID=x&AR_PROJECT_PATH=y"
LOCAL_API = "http://127.0.0.1:50745"
TOKEN = "SECRET_TOKEN_VALUE_12345"


def make_adapter():
    return ctl.Adapter(MCP_URL, TOKEN, LOCAL_API, PROJECT_ID, PROJECT_PATH)


def rpc_result(text, is_error=None, rid=2):
    result = {"content": [{"type": "text", "text": text}]}
    if is_error is not None:
        result["isError"] = is_error
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def rpc_error(message, rid=2):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": message}}


class T1RemovedToolDrift(unittest.TestCase):
    """Defect 1: status must never call the removed projects_get_current."""

    def test_status_never_emits_removed_tool(self):
        adapter = make_adapter()
        projects_payload = json.dumps({"projects": [{"id": PROJECT_ID, "name": "Autark RIG", "openHere": True}]})

        def fake_call_tool(tool, arguments=None):
            adapter.request_log.append(("tools/call", tool))
            return ctl.envelope("ok", data={"content": [{"type": "text", "text": projects_payload}]}, text=projects_payload, tool=tool)

        adapter.call_tool = fake_call_tool
        adapter.local_projects = mock.Mock(return_value=ctl.envelope("ok", data={"projects": [{"id": PROJECT_ID, "path": PROJECT_PATH}]}))
        with mock.patch.object(ctl, "Adapter", return_value=adapter):
            args = ctl.build_parser().parse_args(["status", "--project-id", PROJECT_ID, "--project-path", PROJECT_PATH, "--mcp-url", MCP_URL, "--local-api-url", LOCAL_API, "--mcp-token", TOKEN])
            args.token = TOKEN
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = ctl.cmd_status(args, lambda env: print(json.dumps(env), file=buf))
        called_tools = [t for (_, t) in adapter.request_log if t]
        self.assertNotIn("projects_get_current", called_tools)
        self.assertIn("projects_list", called_tools)
        self.assertEqual(code, 0)

    def test_unknown_tool_error_is_refused_not_ok(self):
        env = ctl.classify_rpc_response(rpc_error("Unknown tool: projects_get_current"), "projects_list")
        self.assertEqual(env["state"], "refused")
        self.assertFalse(env["ok"])


class T2RefusalWithoutIsError(unittest.TestCase):
    """Defect 2: plain-text refusal with no isError must never read ok:true."""

    def test_plain_text_refusal_no_iserror(self):
        refusal = ("agents_spawned_list refused: this process was started without "
                   "AGENTSROOM_AGENT_ID, so the desktop cannot tell which runs are yours.")
        env = ctl.classify_rpc_response(rpc_result(refusal), "agents_spawned_list")
        self.assertEqual(env["state"], "refused")
        self.assertFalse(env["ok"])

    def test_iserror_true_refused(self):
        env = ctl.classify_rpc_response(rpc_result("nope", is_error=True), "backlog_list")
        self.assertEqual(env["state"], "refused")
        self.assertFalse(env["ok"])

    def test_valid_payload_is_ok(self):
        env = ctl.classify_rpc_response(rpc_result('{"projects": []}'), "projects_list")
        self.assertEqual(env["state"], "ok")
        self.assertTrue(env["ok"])


class T3ProjectValidation(unittest.TestCase):
    """Acceptance contract: id+path validated together; never a default fallback."""

    def run_status(self, argv):
        args = ctl.build_parser().parse_args(argv + ["--mcp-url", MCP_URL, "--local-api-url", LOCAL_API, "--mcp-token", TOKEN])
        args.token = TOKEN
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = ctl.cmd_status(args, lambda env: print(json.dumps(env), file=buf))
        return code, buf.getvalue()

    def patch_identity(self, mcp_projects, local_paths):
        payload = json.dumps({"projects": mcp_projects})
        fake_tool = mock.Mock(return_value=ctl.envelope("ok", data={"content": [{"type": "text", "text": payload}]}, text=payload))
        fake_local = mock.Mock(return_value=ctl.envelope("ok", data={"projects": [{"id": pid, "path": p} for pid, p in local_paths]}))
        return mock.patch.multiple(ctl.Adapter, call_tool=fake_tool, local_projects=fake_local, create=True), fake_tool

    def test_matching_id_and_path_exits_0_with_name(self):
        patcher, _ = self.patch_identity([{"id": PROJECT_ID, "name": "Autark RIG — Build & Integration"}], [(PROJECT_ID, PROJECT_PATH)])
        with patcher:
            code, out = self.run_status(["status", "--project-id", PROJECT_ID, "--project-path", PROJECT_PATH])
        self.assertEqual(code, 0)
        self.assertIn("Autark RIG", out)

    def test_wrong_path_is_project_mismatch_exit_3(self):
        patcher, _ = self.patch_identity([{"id": PROJECT_ID, "name": "Autark RIG"}], [(PROJECT_ID, "/somewhere/else")])
        with patcher:
            code, out = self.run_status(["status", "--project-id", PROJECT_ID, "--project-path", PROJECT_PATH])
        self.assertEqual(code, 3)
        self.assertIn("project_mismatch", out)
        self.assertFalse(json.loads(out)["ok"])

    def test_unknown_id_is_project_invalid_exit_3(self):
        patcher, _ = self.patch_identity([{"id": "proj-other", "name": "x"}], [("proj-other", PROJECT_PATH)])
        with patcher:
            code, out = self.run_status(["status", "--project-id", PROJECT_ID, "--project-path", PROJECT_PATH])
        self.assertEqual(code, 3)
        self.assertIn("project_invalid", out)

    def test_missing_args_exit_2_no_default_fallback(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            code, out = self.run_status(["status"])
        self.assertEqual(code, 2)
        self.assertIn("required", out)
        self.assertFalse(json.loads(out)["ok"])

    def test_path_unverifiable_when_local_api_down(self):
        patcher, _ = self.patch_identity([{"id": PROJECT_ID, "name": "x"}], [])
        with patcher:
            with mock.patch.object(ctl.Adapter, "local_projects", return_value=ctl.envelope("transport_error", error="local status API: down"), create=True):
                code, out = self.run_status(["status", "--project-id", PROJECT_ID, "--project-path", PROJECT_PATH])
        self.assertEqual(code, 3)
        self.assertIn("path_unverifiable", out)


class T4JsonSseParity(unittest.TestCase):
    """Defect 3: both response formats parse, and only with a matching id."""

    RESULT = {"jsonrpc": "2.0", "id": 2, "result": {"content": [{"type": "text", "text": '{"a": 1}'}]}}

    def test_json_body_parses(self):
        obj = ctl.parse_mcp_body(json.dumps(self.RESULT), "application/json", 2)
        self.assertEqual(obj, self.RESULT)

    def test_sse_body_parses_to_same_object(self):
        sse = 'event: message\ndata: {"jsonrpc":"2.0","id":99,"result":{"content":[{"type":"text","text":"notification"}]}}\n\nevent: message\ndata: ' + json.dumps(self.RESULT) + "\n\n"
        obj = ctl.parse_mcp_body(sse, "text/event-stream", 2)
        self.assertEqual(obj, self.RESULT)

    def test_mismatched_id_is_never_used(self):
        sse = 'data: {"jsonrpc":"2.0","id":99,"result":{"content":[{"type":"text","text":"wrong"}]}}\n\n'
        self.assertIsNone(ctl.parse_mcp_body(sse, "text/event-stream", 2))
        self.assertIsNone(ctl.parse_mcp_body(json.dumps({"jsonrpc": "2.0", "id": 99, "result": {}}), "application/json", 2))

    def test_no_data_line_is_invalid_response_not_empty_ok(self):
        env = ctl.classify_rpc_response(ctl.parse_mcp_body("<html>gateway error</html>", "text/html", 2), "projects_list")
        self.assertEqual(env["state"], "invalid_response")
        self.assertFalse(env["ok"])


class FakeResp:
    def __init__(self, payload, headers=None):
        self._payload = payload
        self.headers = headers or {}

    def read(self):
        return self._payload.encode() if isinstance(self._payload, str) else self._payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def make_fake_urlopen(call_log, fail_tools=True):
    """Answer initialize; fail every tools/call with socket.timeout (or succeed)."""

    def fake_urlopen(req, timeout=None):
        body = json.loads(req.data.decode())
        method = body.get("method")
        call_log.append((method, timeout))
        if method == "initialize":
            return FakeResp(json.dumps({"jsonrpc": "2.0", "id": body.get("id"), "result": {
                "protocolVersion": "2024-11-05", "capabilities": {},
                "serverInfo": {"name": "AgentsRoom-MCP", "version": "1.273.0"}}}))
        if fail_tools:
            raise socket.timeout("timed out")
        return FakeResp(json.dumps(rpc_result('{"projects": []}', rid=body.get("id"))))

    return fake_urlopen


class T5AmbiguousTimeout(unittest.TestCase):
    """Defect 4: native approval window respected; timeout = unknown, never retried."""

    def test_agents_spawn_timeout_is_unknown_without_retry(self):
        call_log = []
        adapter = make_adapter()
        with mock.patch.object(ctl.urllib.request, "urlopen", side_effect=make_fake_urlopen(call_log)):
            env = adapter.call_tool("agents_spawn", {"prompt": "x"})
        self.assertEqual(env["state"], "timeout_unknown")
        self.assertFalse(env["ok"])
        self.assertIn(("tools/call", 210), call_log)  # native approval budget used
        tool_calls = [t for (_, t) in adapter.request_log if t]
        self.assertEqual(tool_calls.count("agents_spawn"), 1)  # zero auto-retry

    def test_read_timeout_budget_is_45s(self):
        call_log = []
        adapter = make_adapter()
        with mock.patch.object(ctl.urllib.request, "urlopen", side_effect=make_fake_urlopen(call_log)):
            adapter.call_tool("projects_list", {})
        self.assertIn(("tools/call", 45), call_log)


class T6SecretRedaction(unittest.TestCase):
    """Credential values never appear in echoed errors."""

    def test_token_redacted_in_transport_error(self):
        def fake_urlopen(req, timeout=None):
            raise urllib.error.URLError("connection refused for " + TOKEN)

        adapter = make_adapter()
        with mock.patch.object(ctl.urllib.request, "urlopen", side_effect=fake_urlopen):
            env = adapter.call_tool("projects_list", {})
        self.assertEqual(env["state"], "transport_error")
        self.assertNotIn(TOKEN, json.dumps(env))
        self.assertIn("[REDACTED]", env["error"])


class CorrectiveRegressions(unittest.TestCase):
    def test_local_api_uses_its_own_bearer_token(self):
        adapter = ctl.Adapter(MCP_URL, TOKEN, LOCAL_API, PROJECT_ID, PROJECT_PATH,
                              local_api_token="LOCAL_API_SYNTHETIC")
        with mock.patch.object(ctl.urllib.request, "urlopen", return_value=FakeResp('{"projects": []}')) as request:
            result = adapter.local_projects()
        self.assertEqual(result["state"], "ok")
        self.assertEqual(request.call_args.args[0].get_header("Authorization"),
                         "Bearer LOCAL_API_SYNTHETIC")
        self.assertNotIn(TOKEN, str(request.call_args.args[0].headers))

    def test_local_api_without_credential_does_not_send(self):
        with mock.patch.object(ctl.urllib.request, "urlopen") as request:
            result = make_adapter().local_projects()
        self.assertFalse(result["ok"])
        request.assert_not_called()

    def test_status_reuses_validated_record_without_second_refusal_call(self):
        adapter = make_adapter()
        adapter.call_tool = mock.Mock(side_effect=[
            ctl.envelope("ok", text=json.dumps({"projects": [{"id": PROJECT_ID, "name": "Validated"}]})),
            ctl.envelope("refused", text="Unknown tool: projects_list")])
        adapter.local_projects = mock.Mock(return_value=ctl.envelope("ok", data={
            "projects": [{"id": PROJECT_ID, "path": PROJECT_PATH}]}))
        args = ctl.build_parser().parse_args(["status", "--project-id", PROJECT_ID,
            "--project-path", PROJECT_PATH, "--mcp-url", MCP_URL, "--local-api-url", LOCAL_API])
        args.token = TOKEN
        outputs = []
        with mock.patch.object(ctl, "Adapter", return_value=adapter):
            code = ctl.cmd_status(args, outputs.append)
        self.assertEqual(code, 0)
        self.assertEqual(outputs[0]["data"]["project"]["name"], "Validated")
        adapter.call_tool.assert_called_once_with("projects_list", {})

    def test_typed_and_text_failures_never_succeed(self):
        for payload in ('{"ok":false,"error":"Permission denied"}',
                        '{"success":false}', 'Access denied', 'Permission denied'):
            with self.subTest(payload=payload):
                result = ctl.classify_rpc_response(rpc_result(payload), "projects_list")
                self.assertEqual(result["state"], "refused")
                self.assertFalse(result["ok"])

    def test_empty_and_malformed_payloads_never_succeed(self):
        for payload in ('', '{}', 'null', '[]', 'not json', '{"projects":{}}'):
            with self.subTest(payload=payload):
                result = ctl.classify_rpc_response(rpc_result(payload), "projects_list")
                self.assertEqual(result["state"], "invalid_response")
                self.assertFalse(result["ok"])
        for content in ([], [{"type": "text", "text": 123}], None):
            self.assertFalse(ctl.classify_rpc_response({"result": {"content": content}}, "projects_list")["ok"])

    def test_structured_content_supported_and_failures_preserved(self):
        for data, expected in (({"projects": []}, "ok"),
                               ({"ok": False, "error": "Denied"}, "refused")):
            with self.subTest(data=data):
                result = ctl.classify_rpc_response({"result": {"structuredContent": data}}, "projects_list")
                self.assertEqual(result["state"], expected)

    def test_live_accepts_native_members_payload(self):
        for members in ([], [{"id": "synthetic-agent", "name": "Worker"}]):
            with self.subTest(members=members):
                payload = {"you": "synthetic-reviewer", "members": members,
                           "projectInbox": {}, "note": "native response fixture"}
                result = ctl.classify_rpc_response(rpc_result(json.dumps(payload)), "agents_list_live")
                self.assertEqual(result["state"], "ok")
                self.assertTrue(result["ok"])
                self.assertEqual(result["data"], payload)

    def test_initialize_rpc_error_stops_before_tool_request(self):
        adapter = make_adapter()
        with mock.patch.object(adapter, "_post_rpc", side_effect=[
            rpc_error("Access denied", rid=1), rpc_result('{"projects": []}')]) as post:
            result = adapter.call_tool("projects_list")
        self.assertEqual(result["state"], "refused")
        self.assertEqual(result["error"], "Access denied")
        self.assertEqual(post.call_count, 1)
        self.assertNotIn(("tools/call", "projects_list"), adapter.request_log)

    def test_initialize_transport_failures_are_preserved_without_retry(self):
        for error, expected in ((socket.timeout("timeout"), "timeout_unknown"),
                (urllib.error.HTTPError(MCP_URL, 401, "Unauthorized", {}, io.BytesIO(b"Unauthorized")), "transport_error")):
            with self.subTest(state=expected):
                with mock.patch.object(ctl.urllib.request, "urlopen", side_effect=error) as request:
                    result = make_adapter().call_tool("projects_list")
                if isinstance(error, urllib.error.HTTPError):
                    error.close()
                self.assertEqual(result["state"], expected)
                self.assertEqual(request.call_count, 1)

    def test_multiline_sse_event_assembly(self):
        body = ': heartbeat\r\nevent: message\r\ndata: {"jsonrpc":"2.0",\r\ndata: "id":2,"result":{"content":[]}}\r\n\r\n'
        self.assertEqual(ctl.parse_mcp_body(body, "text/event-stream", 2),
                         {"jsonrpc": "2.0", "id": 2, "result": {"content": []}})

    def test_response_id_type_must_match_for_json_and_sse(self):
        for response_id in (True, False, 1.0, "1", None, [], {}):
            for content_type in ("application/json", "text/event-stream"):
                with self.subTest(response_id=response_id, content_type=content_type):
                    body = json.dumps({"jsonrpc": "2.0", "id": response_id, "result": {}})
                    if content_type == "text/event-stream":
                        body = "data: " + body + "\n\n"
                    self.assertIsNone(ctl.parse_mcp_body(body, content_type, 1))
        self.assertIsNotNone(ctl.parse_mcp_body('{"jsonrpc":"2.0","id":"1","result":{}}',
                                              "application/json", "1"))

    def test_mismatched_scope_blocks_every_project_read(self):
        for command, tool in (("projects", "projects_list"), ("teams", "teams_list"),
                              ("backlog", "backlog_list"), ("live", "agents_list_live")):
            with self.subTest(command=command):
                args = ctl.build_parser().parse_args([command, "--project-id", PROJECT_ID,
                    "--project-path", "/wrong/path", "--mcp-url", MCP_URL, "--local-api-url", LOCAL_API])
                args.token = TOKEN
                outputs = []
                with mock.patch.object(ctl.Adapter, "call_tool", return_value=ctl.envelope("ok",
                    text=json.dumps({"projects": [{"id": PROJECT_ID}]}))) as call:
                    with mock.patch.object(ctl.Adapter, "local_projects", return_value=ctl.envelope("ok",
                        data={"projects": [{"id": PROJECT_ID, "path": PROJECT_PATH}]})):
                        code = ctl.cmd_passthrough(tool, args, outputs.append)
                self.assertEqual(code, 3)
                self.assertFalse(outputs[0]["ok"])
                self.assertIn("project_mismatch", outputs[0]["error"])
                call.assert_called_once_with("projects_list", {})

    def test_all_cli_output_states_redact_both_credentials(self):
        local_token = 'LOCAL_SYNTHETIC_TOKEN_"\\_123'
        for json_flag in ([], ["--json"]):
            for state in ("ok", "refused", "invalid_response", "transport_error", "timeout_unknown"):
                with self.subTest(state=state, json_flag=json_flag):
                    payload = {"projects": [], TOKEN: {"nested": [TOKEN, local_token]}}
                    result = ctl.envelope(state, data=payload, text=TOKEN + " " + local_token,
                                          error=TOKEN + " " + local_token)
                    buf = io.StringIO()
                    with mock.patch.object(ctl, "_resolve_token", return_value=TOKEN), \
                         mock.patch.object(ctl, "_default_local_api_config", return_value={"url": LOCAL_API, "token": local_token}), \
                         mock.patch.object(ctl, "_resolve_targets", return_value=("", "")), \
                         mock.patch.object(ctl.Adapter, "call_tool", return_value=result), redirect_stdout(buf):
                        code = ctl.main(["projects", "--mcp-url", MCP_URL] + json_flag)
                    output = json.loads(buf.getvalue())
                    self.assertEqual(code, ctl.STATE_EXIT[state])
                    self.assertNotIn(TOKEN, json.dumps(output))
                    self.assertNotIn(local_token, str(output))
                    self.assertIn("[REDACTED]", str(output))

    def test_raw_rpc_error_redacted_at_cli_boundary(self):
        buf = io.StringIO()
        with mock.patch.object(ctl, "_resolve_token", return_value=TOKEN), \
             mock.patch.object(ctl, "_resolve_targets", return_value=("", "")), \
             mock.patch.object(ctl.Adapter, "_post_rpc", return_value=rpc_error("Access denied " + TOKEN)), \
             redirect_stdout(buf):
            code = ctl.main(["projects", "--mcp-url", MCP_URL, "--json"])
        self.assertEqual(code, 1)
        self.assertNotIn(TOKEN, buf.getvalue())
        self.assertIn("[REDACTED]", buf.getvalue())

    def test_only_read_commands_are_exposed(self):
        for name in ("status", "projects", "teams", "backlog", "live"):
            self.assertEqual(ctl.build_parser().parse_args([name]).command, name)
        for name in ("dispatch", "stop", "force-close", "spawn"):
            with self.subTest(command=name), redirect_stdout(io.StringIO()), \
                 mock.patch("sys.stderr", new=io.StringIO()), self.assertRaises(SystemExit) as failure:
                ctl.build_parser().parse_args([name])
            self.assertEqual(failure.exception.code, 2)

    def test_cli_redacts_credentials_inside_json_encoded_text(self):
        local_token = 'LOCAL_"\\_TOKEN_é'
        text = json.dumps({"projects": [], "diagnostic": [TOKEN, local_token]})
        buf = io.StringIO()
        with mock.patch.object(ctl, "_resolve_token", return_value=TOKEN), \
             mock.patch.object(ctl, "_default_local_api_config", return_value={"url": LOCAL_API, "token": local_token}), \
             mock.patch.object(ctl, "_resolve_targets", return_value=("", "")), \
             mock.patch.object(ctl.Adapter, "call_tool", return_value=ctl.classify_rpc_response(rpc_result(text), "projects_list")), \
             redirect_stdout(buf):
            code = ctl.main(["projects", "--mcp-url", MCP_URL, "--json"])
        output = json.loads(buf.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(output["data"]["diagnostic"], ["[REDACTED]", "[REDACTED]"])
        self.assertEqual(json.loads(output["text"])["diagnostic"], ["[REDACTED]", "[REDACTED]"])


if __name__ == "__main__":
    unittest.main()
