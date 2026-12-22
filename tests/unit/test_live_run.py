"""The live-run executor, on a scripted provider: the three systems, the hard stop, the signals, the packet."""

import json
import re
from pathlib import Path

import pytest

from humour_engine.analysis.prompt import PLAIN_SYSTEM, SYSTEM
from humour_engine.evaluation.judging import PacketError, read_packet, score
from humour_engine.evaluation.live_run import (
    NO_READING,
    SYSTEMS,
    judging_packet,
    run_plan,
    write_outputs,
    write_packet,
)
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
    assert {it["item"] for it in key["key"].values()} == {r["item"] for r in report["outputs"]}
    assert all(set(it["labels"].values()) == {"plain", "ontology", "engine"} for it in key["key"].values())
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


SAVED = ROOT / "evals" / "reports" / "live-run-2026-11-29.json"


def _fill(packet: str, key: dict, right: dict[str, int], partly: str | None = None) -> str:
    """Mark each system right on its first N readings and wrong on the rest (`partly` marks that system's rest partly)."""
    left, out, system = dict(right), [], None
    for line in packet.splitlines():
        if line.startswith("### "):
            number, label = line[4:-1], line[-1]
            system = key["key"][number]["labels"][label]
        elif line.startswith("Right mechanism: "):
            answer = "yes" if left[system] > 0 else "partly" if system == partly else "no"
            left[system] -= 1
            line = line.replace(f"[ ] {answer}", f"[x] {answer}", 1)
        out.append(line)
    return "\n".join(out)


def test_the_packet_on_main_is_the_saved_report_and_hides_which_system_spoke():
    packet, key = judging_packet(json.loads(SAVED.read_text()))
    # A person's marks may be on main by now; the words they judged must still be the report's.
    assert re.sub(r"\[[xX ]\]", "[ ]", (SAVED.parent / f"{SAVED.stem}-judging.md").read_text()) == packet
    assert json.loads((SAVED.parent / f"{SAVED.stem}-judging-key.json").read_text()) == key
    # Only two of the three systems fill the mechanism field or mark a main reading, and each fails in its own words.
    # The systems quote evidence and give a separate reason unequally often, so neither has a line of its own.
    for tell in ("- Evidence:", "Why:", "Mechanism:", "(main)", "none given", "interpretation_rejected", "status failed", "rephrase", "isarc"):
        assert tell not in packet, tell
    for block in re.split(r"(?m)^### ", packet)[1:]:
        said = block.split("\n\n", 2)[1].splitlines()
        assert said == [NO_READING] or (said[0].startswith("Verdict: ") and said[1:]
                                        and all(ln.startswith("- Reading: ") for ln in said[1:])), said
    readings = read_packet(packet)
    assert len(readings) == 165 and sum(a is None for a in readings.values()) == packet.count(NO_READING) == 13
    assert packet.count("Right mechanism: [ ] yes [ ] partly [ ] no") == 152


def test_no_number_from_a_packet_nobody_finished():
    packet, key = judging_packet(json.loads(SAVED.read_text()))
    with pytest.raises(PacketError, match="152 readings have no 'Right mechanism' answer"):
        score(packet, key)
    twice = packet.replace("Right mechanism: [ ] yes [ ] partly", "Right mechanism: [x] yes [x] partly", 1)
    with pytest.raises(PacketError, match="tick one of"):
        score(twice, key)
    with pytest.raises(PacketError, match="do not hold the same readings"):
        score(packet.split("## 55\n")[0], key)


def test_the_north_star_reading_is_engine_minus_plain_over_every_item():
    packet, key = judging_packet(json.loads(SAVED.read_text()))
    got = score(_fill(packet, key, {"plain": 11, "ontology": 20, "engine": 33}, partly="engine"), key)
    assert got["items"] == 55 and {s: got["systems"][s]["right"] for s in SYSTEMS} == {"plain": 11, "ontology": 20, "engine": 33}
    # 33 of 55 less 11 of 55: a refused reading stays in the denominator, and "partly" is not right.
    assert got["value"] == 40.0 and got["systems"]["engine"]["no_reading"] == 5 and got["systems"]["engine"]["partly"] == 17
    assert got["value_with_partly_as_half"] == 55.5
    assert got["ci95"][0] < 40 < got["ci95"][1] and got["interval_excludes_zero"]
    assert got["families"] < got["items"]  # a text and its rephrase are one family
    level = score(_fill(packet, key, {"plain": 0, "ontology": 0, "engine": 0}), key)
    assert level["value"] == 0 and not level["interval_excludes_zero"]


def test_a_marked_packet_is_never_rebuilt_over(tmp_path):
    report = run_plan(_plan(1), EchoProvider())
    packet, _ = write_packet(report, tmp_path, "run")
    packet.write_text(packet.read_text().replace("[ ] yes", "[X] yes", 1))
    with pytest.raises(FileExistsError, match="never overwritten"):
        write_packet(report, tmp_path, "run")
