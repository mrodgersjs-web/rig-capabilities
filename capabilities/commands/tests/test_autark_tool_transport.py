import importlib.util
import io
import json
from pathlib import Path
import unittest
import urllib.error
import urllib.request

SPEC = importlib.util.spec_from_file_location("autark_probe", Path(__file__).parents[1] / "autark-tool-transport-probe.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class SyntheticTransportTests(unittest.TestCase):
    def event(self, fragment, index=0, name=None, finish=None):
        function = {"arguments": fragment}
        if name:
            function["name"] = name
        return {"choices": [{"index": 0, "delta": {"tool_calls": [{"index": index, "function": function}]}, "finish_reason": finish}]}

    def test_fragmented_direct_args_execute_installed_parser(self):
        parser, _ = probe.installed_parser()
        raw = json.dumps(probe.EXPECTED_ARGS)
        result = probe.summarize([self.event(raw[:12], name=probe.SYNTHETIC_TOOL), self.event(raw[12:], finish="tool_calls")], parser, "direct", {"saw_done": True})
        self.assertTrue(result["tool_arguments_pass"])
        self.assertEqual(result["calls"][0]["installed_parser"]["value"], {"query": "AR_RIG_SYNTHETIC_QUERY_001", "limit": 3})
        self.assertEqual([f["event_index"] for f in result["calls"][0]["fragments"]], [0, 1])

    def test_missing_terminal_or_length_finish_never_passes(self):
        parser, _ = probe.installed_parser()
        raw = json.dumps(probe.EXPECTED_ARGS)
        for finish, terminal in [(None, {"saw_done": True}), ("length", {"saw_done": True}), ("tool_calls", {})]:
            result = probe.summarize([self.event(raw, name=probe.SYNTHETIC_TOOL, finish=finish)], parser, "direct", terminal)
            self.assertFalse(result["tool_arguments_pass"])

    def test_native_ignores_object_arguments_and_nonstring_names(self):
        events = [self.event({"query": "fixture"}, name=123)]
        calls, _, _ = probe.assemble_events(events)
        self.assertEqual(calls[0], {"name": "", "arguments": ""})

    def test_model_error_after_valid_arguments_never_passes(self):
        parser, _ = probe.installed_parser()
        events = [self.event(json.dumps(probe.EXPECTED_ARGS), name=probe.SYNTHETIC_TOOL, finish="tool_calls"),
                  {"error": {"code": "synthetic_error"}}]
        result = probe.summarize(events, parser, "direct", {"saw_done": True})
        self.assertFalse(result["tool_arguments_pass"])
        self.assertTrue(result["model_error"])

    def test_live_candidate_listener_rejects_nonfixture_input_and_closes(self):
        payload = probe.request_payload("openai-codex/gpt-6.1-sol", "wrapper")
        candidate = Path(__file__).parents[1] / "autark-model-mirror.candidate.cjs"
        with probe.isolated_candidate(candidate, payload, "aside-chatgpt-pool") as (url, state):
            request = urllib.request.Request(url, data=b'{"synthetic_unexpected":true}',
                headers={"Authorization": "Bearer AR_SYNTHETIC_INBOUND"})
            with self.assertRaises(urllib.error.HTTPError) as failure:
                urllib.request.urlopen(request, timeout=5)
            self.assertEqual(failure.exception.code, 403)
            failure.exception.close()
        self.assertTrue(state["cleaned"])
        self.assertEqual(state["forwarding"], [])

    def test_empty_wrapper_args_fail_even_with_valid_json(self):
        parser, _ = probe.installed_parser()
        raw = json.dumps({"name": probe.SYNTHETIC_TOOL, "args": {}})
        result = probe.summarize([self.event(raw, name=probe.SYNTHETIC_WRAPPER)], parser, "wrapper")
        self.assertFalse(result["tool_arguments_pass"])
        self.assertTrue(result["calls"][0]["installed_parser"]["defined"])

    def test_native_name_fragments_append_and_missing_index_creates_new_call(self):
        events = [self.event('{}', name=probe.SYNTHETIC_TOOL), self.event('{}', name=probe.SYNTHETIC_TOOL)]
        calls, _, _ = probe.assemble_events(events)
        self.assertEqual(calls[0]["name"], probe.SYNTHETIC_TOOL + probe.SYNTHETIC_TOOL)
        del events[1]["choices"][0]["delta"]["tool_calls"][0]["index"]
        calls, _, _ = probe.assemble_events(events)
        self.assertEqual(sorted(calls), [0, 1])

    def test_duplicate_complete_arguments_are_not_repaired_or_hidden(self):
        parser, _ = probe.installed_parser()
        raw = json.dumps(probe.EXPECTED_ARGS)
        result = probe.summarize([self.event(raw, name=probe.SYNTHETIC_TOOL), self.event(raw)], parser, "direct")
        self.assertFalse(result["tool_arguments_pass"])
        self.assertFalse(result["calls"][0]["installed_parser"]["defined"])
        self.assertEqual(result["calls"][0]["assembled_arguments"], raw + raw)

    def test_unexpected_values_are_never_retained(self):
        parser, _ = probe.installed_parser()
        secret = "SYNTHETIC_PRIVATE_VALUE_NEVER_SAVE"
        result = probe.summarize([self.event(json.dumps({"query": secret}), name="unexpected_private_tool")], parser, "direct")
        self.assertFalse(result["tool_arguments_pass"])
        self.assertNotIn(secret, json.dumps(result))
        self.assertNotIn("unexpected_private_tool", json.dumps(result))
        self.assertIsNone(result["calls"][0]["assembled_arguments"])

    def test_sse_multiline_and_tool_indices(self):
        event = self.event('{}', index=2, name=probe.SYNTHETIC_TOOL)
        raw = json.dumps(event)
        stream = io.BytesIO(("data: " + raw[:12] + "\ndata: " + raw[12:] + "\n\ndata: [DONE]\n\n").encode())
        events = probe.collect_events(stream)
        calls, _, _ = probe.assemble_events(events)
        self.assertEqual(calls[2]["arguments"], '{}')

    def test_native_wrapper_schema_remains_open_for_query_args(self):
        payload = probe.request_payload("synthetic-model", "wrapper")
        function = payload["tools"][0]["function"]
        self.assertEqual(function["parameters"]["properties"]["args"], {"type": "object"})
        self.assertNotIn("strict", function)
        self.assertIs(probe.request_payload("synthetic-model", "wrapper_non_strict")["tools"][0]["function"]["strict"], False)


if __name__ == "__main__":
    unittest.main()
