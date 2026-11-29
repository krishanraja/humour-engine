"""The live-run executor, on a scripted provider: the three systems, the hard stop, the signals, the packet."""

import json
from pathlib import Path

from humour_engine.analysis.prompt import PLAIN_SYSTEM, SYSTEM
from humour_engine.evaluation.live_run import judging_packet, run_plan, write_outputs
from tests.conftest import ScriptedProvider

ROOT = Path(__file__).resolve().parents[2]
PLAN = json.loads((ROOT / "evals" / "protocols" / "live_run_plan.json").read_text())


class EchoProvider(ScriptedProvider):
    """Quotes the first word of the focus text, so every span resolves; reads rephrases as not_supported."""

    def __init__(self):
        super().__init__([], provider_id="claudecode")

    def interpret(self, system, user, tool, max_output_tokens):
        self.calls.append({"system": system, "user": user, "tool": tool["name"]})
        material = json.loads(user.split("<material>\n", 1)[1].split("\n</material>", 1)[0].replace("\\u003c", "<"))
        seg = material["segments"][-1]
        word = seg["text"].split()[0]
        from humour_engine.models.providers import ProviderResponse

        return ProviderResponse(payload={
            "comic_reading": "not_supported",
            "humour_attempt": {"status": "not_established", "evidence": [{"segment_id": seg["segment_id"], "quote": word}]},
            "interpretations": [],
        }, input_tokens=100, output_tokens=50)


def _plan(n_items):
    plan = dict(PLAN)
    rephrase = [i for i in PLAN["items"] if i["item"].endswith(":rephrase")][:1]
    plan["items"] = PLAN["items"][:n_items] + rephrase
    return plan


def test_plan_is_the_approved_one():
    assert PLAN["max_calls"] == 330 and PLAN["n_items"] == 55 and PLAN["systems"] == ["plain", "ontology", "engine"]


def test_each_item_runs_all_three_systems_with_their_prompts():
    p = EchoProvider()
    report = run_plan(_plan(2), p)
    assert report["calls_made"] == 9 and report["stopped"] is None
    assert [r["system"] for r in report["outputs"]] == ["plain", "ontology", "engine"] * 3
    systems = [c["system"] for c in p.calls]
    assert systems[0] == PLAIN_SYSTEM and systems[1] == SYSTEM and systems[2] == SYSTEM
    assert "ONTOLOGY" not in p.calls[0]["user"] and "ONTOLOGY" in p.calls[1]["user"]
    sig = report["mechanical_signals"]["engine"]
    assert sig["spans"]["proposed"] == sig["spans"]["valid"] == 3 and sig["valid_span_rate"] == 1.0
    assert sig["rephrase_not_supported"] == {"n": 1, "not_supported": 1}
    assert sig["schema_failure_rate_first_call"] == 0 and sig["latency_ms_p50"] is not None


def test_hard_stop_at_max_calls():
    p = EchoProvider()
    report = run_plan(_plan(5), p, max_calls=4)
    assert len(p.calls) == 4 and report["calls_made"] == 4
    assert report["stopped"] == "max_calls 4 reached"
    assert run_plan(_plan(1), EchoProvider(), max_calls=10_000)["max_calls"] == 330  # never above the plan


def test_judging_packet_is_blinded(tmp_path):
    report = run_plan(_plan(2), EchoProvider())
    md, key = judging_packet(report)
    for name in ("plain", "ontology", "engine"):
        assert name not in md.split("Text:", 1)[1]
    assert set(key["key"][PLAN["items"][0]["item"]].values()) == {"plain", "ontology", "engine"}
    paths = write_outputs(report, tmp_path, "live-run-test")
    assert [p.name for p in paths] == ["live-run-test.json", "live-run-test-judging.md", "live-run-test-judging-key.json"]


class FailingProvider(EchoProvider):
    def interpret(self, system, user, tool, max_output_tokens):
        from humour_engine.models.providers import ProviderUnavailable

        self.calls.append({"system": system})
        raise ProviderUnavailable("provider_cli_error", "claude -p failed: usage limit", retryable=True)


def test_stops_after_cli_failures_in_a_row_and_checkpoints():
    seen = []
    report = run_plan(_plan(5), FailingProvider(), stop_after_cli_errors=3, checkpoint=seen.append)
    assert report["calls_made"] == 3 and report["stopped"].startswith("3 provider CLI failures in a row")
    assert len(seen) == 3 and len(seen[-1]["outputs"]) == 3
