"""The 165 replies the live run paid for, put through today's parser and validator. No model call.

Nobody has judged these readings, so this says nothing about whether one is right. It holds two things: a reading that
came through must still come through with the same verdict, and the same reply with one invented quote or one claim to
have heard the speaker must be refused.
"""

import copy
import json
from pathlib import Path

from humour_engine.analysis.core import EngineDeps, analyse
from humour_engine.evaluation.diagnostics import load_cases
from humour_engine.evaluation.live_run import item_request, signals
from tests.conftest import ScriptedProvider

ROOT = Path(__file__).resolve().parents[2]
REPORT = json.loads((ROOT / "evals" / "reports" / "live-run-2026-11-29.json").read_text())
CASES = {c["id"]: c for c in load_cases()}
USABLE = 159  # on 24 December 2026: the 152 of the day, and 7 the validator had refused for the form of a label


def _read(row, payload):
    provider = ScriptedProvider([payload], provider_id="saved")
    deps = EngineDeps(providers={"saved": provider}, prompt_variant=row["system"])
    return analyse(item_request(row, CASES, "saved", 1500), deps)


def _verdict(res):
    return res.comic_reading.value if res.comic_reading else None


def test_no_reading_is_lost_or_turned_into_another():
    rows = REPORT["outputs"]
    assert len(rows) == 165 and all(len(r["raw_payloads"]) == 1 for r in rows)
    now = [_verdict(_read(r, r["raw_payloads"][0])) for r in rows]
    changed = {(r["item"], r["system"]): (r["comic_reading"], v) for r, v in zip(rows, now, strict=True)
               if r["comic_reading"] and v != r["comic_reading"]}
    assert changed == {}
    assert sum(v is not None for v in now) >= USABLE


def test_the_same_replies_are_refused_once_they_invent_something():
    tried = 0
    for row in REPORT["outputs"]:
        payload = row["raw_payloads"][0]
        if row["comic_reading"] is None or not all(i["evidence"] for i in payload["interpretations"]) or not payload["interpretations"]:
            continue
        misquoted, heard = copy.deepcopy(payload), copy.deepcopy(payload)
        for i in misquoted["interpretations"]:
            i["evidence"][0] = {"segment_id": i["evidence"][0]["segment_id"], "quote": "words nobody wrote"}
        for i in heard["interpretations"]:
            i["literal_reading"] += " The speaker laughed."
        for invented in (misquoted, heard):
            res = _read(row, invented)
            assert _verdict(res) is None and not res.interpretations, (row["item"], row["system"])
        tried += 1
    assert tried == 152


def test_a_field_that_gives_one_answer_is_named():
    """The run's own report never said that nearly every reading had missing_context filled. A caller's three boards,
    on which no line could pass, showed it on 23 December."""
    got = signals(REPORT["outputs"], {})
    for system, filled, readings in (("plain", 51, 53), ("ontology", 47, 49), ("engine", 47, 50)):
        answers = got[system]["answers"]
        assert answers["missing_context_filled"] == {"yes": filled, "no": readings - filled}
        assert sum(answers["comic_reading"].values()) == readings
        assert got[system]["one_answer"] == ["missing_context_filled"]
    same = [{**r, "comic_reading": "supported"} for r in REPORT["outputs"] if r["comic_reading"]]
    assert "comic_reading" in signals(same, {})["engine"]["one_answer"]
    assert signals(same[:3], {})["engine"]["one_answer"] == [], "too few readings to say"
