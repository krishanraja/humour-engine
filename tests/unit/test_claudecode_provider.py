"""Claude Code provider: the subscription route, run through a fake subprocess (no network)."""

import json

import pytest

from humour_engine.analysis.core import EngineDeps, analyse
from humour_engine.analysis.prompt import SYSTEM, candidate_tool_schema
from humour_engine.models.providers import ClaudeCodeProvider, ProviderSchemaError, ProviderUnavailable
from tests.conftest import good_payload, make_request


@pytest.fixture(autouse=True)
def _token(monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "test-token-not-real")
    monkeypatch.setenv("HUMOUR_ENGINE_CLAUDE_BIN", "/usr/bin/claude-fake")


def _ok(payload, structured=False, usage=None):
    body = {"type": "result", "subtype": "success", "is_error": False, "num_turns": 1,
            "usage": usage if usage is not None else {"input_tokens": 900, "cache_read_input_tokens": 100, "output_tokens": 250}}
    if structured:
        body["structured_output"] = payload
        body["result"] = ""
    else:
        body["result"] = json.dumps(payload)
    return 0, json.dumps(body), ""


class FakeRunner:
    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, cmd, stdin):
        self.calls.append({"cmd": cmd, "stdin": stdin})
        return self.replies.pop(0)


def _req():
    return make_request(provider_policy={"allowed_provider_ids": ["claudecode"], "allow_external_inference": True})


def test_command_has_system_prompt_model_no_tools_and_schema():
    run = FakeRunner(_ok(good_payload()))
    p = ClaudeCodeProvider(model="claude-sonnet-5-5", runner=run)
    tool = candidate_tool_schema()
    resp = p.interpret(SYSTEM, "MATERIAL", tool, 1500)
    cmd = run.calls[0]["cmd"]
    assert cmd[:2] == ["/usr/bin/claude-fake", "-p"]
    assert cmd[cmd.index("--model") + 1] == "claude-sonnet-5-5"
    assert cmd[cmd.index("--output-format") + 1] == "json"
    assert cmd[cmd.index("--system-prompt") + 1] == SYSTEM  # the published prompt, unchanged
    assert cmd[cmd.index("--tools") + 1] == ""
    assert json.loads(cmd[cmd.index("--json-schema") + 1]) == tool["input_schema"]
    assert "test-token-not-real" not in " ".join(cmd)  # the token stays in the environment
    assert run.calls[0]["stdin"].startswith("MATERIAL")
    assert "JSON object" in run.calls[0]["stdin"]
    assert resp.payload["comic_reading"] == "supported"
    assert resp.input_tokens == 1000 and resp.output_tokens == 250


def test_structured_output_and_fenced_reply_both_parse():
    tool = candidate_tool_schema()
    p = ClaudeCodeProvider(runner=FakeRunner(_ok(good_payload(), structured=True)))
    assert p.interpret(SYSTEM, "u", tool, 1500).payload["interpretations"][0]["id"] == "i1"
    body = {"is_error": False, "result": "```json\n" + json.dumps(good_payload()) + "\n```", "usage": {}}
    p = ClaudeCodeProvider(runner=FakeRunner((0, json.dumps(body), "")))
    resp = p.interpret(SYSTEM, "u", tool, 1500)
    assert resp.payload["comic_reading"] == "supported"
    assert resp.input_tokens is None and resp.output_tokens is None  # unknown, never zero


def test_no_cli_schema_flag():
    run = FakeRunner(_ok(good_payload()))
    ClaudeCodeProvider(runner=run, cli_json_schema=False).interpret(SYSTEM, "u", candidate_tool_schema(), 1500)
    assert "--json-schema" not in run.calls[0]["cmd"]


def test_schema_failure_and_cli_failure_map_to_provider_unavailable():
    tool = candidate_tool_schema()
    bad = good_payload()
    bad["comic_reading"] = "hilarious"
    with pytest.raises(ProviderSchemaError) as e:
        ClaudeCodeProvider(runner=FakeRunner(_ok(bad))).interpret(SYSTEM, "u", tool, 1500)
    assert any("comic_reading" in x for x in e.value.problems)
    not_json = (0, json.dumps({"is_error": False, "result": "I think it is funny."}), "")
    with pytest.raises(ProviderSchemaError):
        ClaudeCodeProvider(runner=FakeRunner(not_json)).interpret(SYSTEM, "u", tool, 1500)
    for reply in [(1, "", "auth failed"), (0, json.dumps({"is_error": True, "subtype": "error_during_execution"}), ""),
                  (0, "not json", "")]:
        with pytest.raises(ProviderUnavailable) as e:
            ClaudeCodeProvider(runner=FakeRunner(reply)).interpret(SYSTEM, "u", tool, 1500)
        assert e.value.code == "provider_cli_error"


def test_unknown_keys_are_left_to_the_engine():
    payload = good_payload()
    payload["interpretations"][0]["mechanism"] = "pun"  # pruned by the engine, not a schema failure
    resp = ClaudeCodeProvider(runner=FakeRunner(_ok(payload))).interpret(SYSTEM, "u", candidate_tool_schema(), 1500)
    assert resp.payload["interpretations"][0]["mechanism"] == "pun"


def test_labels_and_citations_are_left_to_the_engine():
    """The published schema says more than the reply contract. Held to it here, one label too many would cost the
    whole reply, or a second call; the validator judges it one interpretation at a time."""
    payload = good_payload()
    payload["interpretations"][0].update(
        labels_by_axis={"mechanism": ["ambiguity"], "structure": ["one_liner", "notice"], "target": ["self"]},
        context_claims=[{"claim": "the advert used the word", "source_kind": "provided_fact"}])
    run = FakeRunner(_ok(payload))
    req = _req()
    req.context.provided_facts = ["The bank's advert promised interest."]
    res = analyse(req, EngineDeps(providers={"claudecode": ClaudeCodeProvider(runner=run)}))
    assert len(run.calls) == 1 and res.status.value == "complete"
    assert res.interpretations[0].labels_by_axis == {"mechanism": ["ambiguity"], "structure": ["one_liner"]}
    assert len(res.limitations) == 3  # two labels dropped, one fact filled in


def test_available_needs_token_and_binary(monkeypatch):
    assert ClaudeCodeProvider.available()
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN")
    assert not ClaudeCodeProvider.available()
    with pytest.raises(ProviderUnavailable):
        ClaudeCodeProvider(runner=FakeRunner()).interpret(SYSTEM, "u", candidate_tool_schema(), 1500)


def test_engine_repairs_a_schema_failure_once():
    bad = good_payload()
    bad["comic_reading"] = "hilarious"
    run = FakeRunner(_ok(bad), _ok(good_payload()))
    res = analyse(_req(), EngineDeps(providers={"claudecode": ClaudeCodeProvider(runner=run)}))
    assert len(run.calls) == 2
    assert "failed schema validation" in run.calls[1]["stdin"]
    assert res.status.value == "complete"
    assert res.usage.retries == 1


def test_engine_stops_after_one_failed_repair():
    bad = good_payload()
    bad["comic_reading"] = "hilarious"
    run = FakeRunner(_ok(bad), _ok(bad), _ok(bad))
    req = make_request(provider_policy={"allowed_provider_ids": ["claudecode"], "allow_external_inference": True},
                       budget={"max_model_calls": 4})
    res = analyse(req, EngineDeps(providers={"claudecode": ClaudeCodeProvider(runner=run)}))
    assert len(run.calls) == 2
    assert res.status.value == "failed"
    assert any(e.code == "provider_schema_invalid" for t in res.task_results for e in t.errors)
