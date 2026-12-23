"""Replies that rest on a supplied fact, and labels a reply puts in the wrong place: what is accepted, what is
recorded, what is still refused, and what the tool schema tells the model beforehand."""

import json

import jsonschema
import pytest

from humour_engine.analysis.core import EngineDeps, analyse
from humour_engine.analysis.prompt import candidate_tool_schema
from humour_engine.analysis.validate import fact_index
from humour_engine.evaluation.diagnostics import case_request, check, load_cases
from humour_engine.models.providers import REPO_ROOT, ControlCenterProvider, FixtureProvider
from humour_engine.taxonomy import load_taxonomy
from tests.conftest import good_payload, make_request

PACK = REPO_ROOT / "data" / "fixtures" / "supplied_fact_cases.yaml"
CASES = load_cases(PACK)
ONE = {"provided_facts": ["The bank's advert promised interest."]}
TWO = {"provided_facts": ["The bank's advert promised interest.", "The speaker is a customer."]}


def _payload(ref="0", **interpretation):
    pl = good_payload()
    claim = {"claim": "the advert used the word", "source_kind": "provided_fact"}
    if ref is not ...:
        claim["source_ref"] = ref
    pl["interpretations"][0].update({"context_claims": [claim], **interpretation})
    return pl


def _refusal(res):
    """What the only interpretation was refused for, once it is sure that nothing of it is left in the result."""
    assert res.status.value == "failed" and res.comic_reading is None
    assert [e.code for e in res.task_results[0].errors] == ["no_valid_interpretation"]
    assert not (res.interpretations or res.evidence or res.context_dependencies or res.limitations)
    rejected = [e.message for e in res.errors if e.code == "interpretation_rejected"]
    assert len(rejected) == 1
    return rejected[0]


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_recorded_replies(case):
    res = analyse(case_request(case, ["fixture"]), EngineDeps(providers={"fixture": FixtureProvider(PACK)}))
    exp = case["expect"]
    fixture_banner, *notes = res.limitations
    assert fixture_banner.startswith("FIXTURE MODE")
    if "refused" in exp:
        res.limitations = notes
        assert _refusal(res) == exp["refused"]
        return
    assert check(case, res) == []
    facts = [d for d in res.context_dependencies if d.source_kind == "provided_fact"]
    assert [d.source_ref for d in facts] == exp["facts"]
    assert {d.verification_status for d in facts} == {"supplied"}
    assert notes == exp["notes"]
    assert "target" not in res.interpretations[0].labels_by_axis
    own = case["fixture_response"]["interpretations"][0]["target"]["target"]
    assert res.interpretations[0].target_and_subject.target == own


@pytest.mark.parametrize("ref, supplied, index", [
    ("0", 1, 0), ("1", 2, 1), ("#0", 1, 0), ("#1", 2, 1), (" 0 ", 1, 0), ("63", 64, 63),
    ("provided_facts[0]", 1, 0), ("provided_facts[1]", 2, 1), ("provided_fact[0]", 1, 0), ("provided_fact[1]", 2, 1),
    (None, 1, 0), ("", 1, 0), ("  ", 1, 0),  # nothing named, and one fact it can mean
])
def test_each_unambiguous_citation_is_that_fact(ref, supplied, index):
    assert fact_index(ref, supplied) == index


@pytest.mark.parametrize("ref, supplied", [
    ("1", 1), ("#1", 1), ("provided_facts[1]", 1), ("provided_fact[2]", 2), ("0", 0), ("provided_facts[0]", 0),  # no such fact
    (None, 0), (None, 2), ("", 2), ("  ", 3),  # nothing named, and none or several it could mean
    ("-1", 3), ("provided_facts[-1]", 3), ("²", 1), ("٠", 1), ("0.0", 1), ("9" * 5000, 1),
    ("first", 1), ("fact 0", 1), ("fact 1", 2), ("#", 1), ("provided_facts", 1), ("provided_facts[]", 1), ("provided_facts[0", 1),
    ("facts[0]", 1), ("known_references[0]", 1), ("provided_facts[0][1]", 2),
    ("0,1", 2), ("0 1", 2), ("provided_facts[0], provided_facts[1]", 2), ("The bank's advert promised interest.", 1),
])
def test_anything_else_cites_nothing(ref, supplied):
    assert fact_index(ref, supplied) is None


@pytest.mark.parametrize("ref, context, kept", [("provided_fact[1]", TWO, "1"), ("#0", TWO, "0"), (1, TWO, "1"), (0, ONE, "0")])
def test_the_result_carries_the_bare_number(scripted, ref, context, kept):
    _, deps = scripted(_payload(ref))
    res = analyse(make_request(context=context), deps)
    assert res.status.value == "complete" and res.limitations == []
    assert [(d.source_ref, d.verification_status) for d in res.context_dependencies] == [(kept, "supplied")]


@pytest.mark.parametrize("ref, context", [(1, ONE), ("provided_facts[2]", TWO), (..., TWO), (None, TWO), ("", TWO), (None, {}), ("0", {})])
def test_a_fact_that_was_not_supplied_or_not_named_is_refused(scripted, ref, context):
    _, deps = scripted(_payload(ref))
    res = analyse(make_request(context=context), deps)
    assert _refusal(res) == "i1: provided_fact claim does not cite a supplied fact index"


def test_a_filled_in_fact_never_covers_for_an_invented_quote(scripted):
    _, deps = scripted(_payload(..., evidence=[{"segment_id": "t1", "quote": "promised a fortune"}]))
    assert "quote not found verbatim" in _refusal(analyse(make_request(context=ONE), deps))


def test_true_is_not_a_fact_number(scripted):
    _, deps = scripted(_payload(True))
    res = analyse(make_request(context=TWO, budget={"max_model_calls": 1}), deps)
    assert res.task_results[0].errors[0].code == "malformed_output"


def test_a_misplaced_or_extra_label_is_dropped_alone_and_named(scripted):
    labels = {"mechanism": ["ambiguity", "misdirection"], "target": ["self"], "structure": ["one_liner", "notice", "headline"]}
    _, deps = scripted(_payload(labels_by_axis=labels, target={"target": "institution", "subject": "the bank"}))
    res = analyse(make_request(context=ONE), deps)
    kept = res.interpretations[0]
    assert kept.labels_by_axis == {"mechanism": ["ambiguity", "misdirection"], "structure": ["one_liner"]}
    assert kept.target_and_subject.target == "institution"  # the reply's own field, never overwritten by the label
    assert res.limitations == [
        "i1: label target ['self'] dropped: the target is read from the interpretation's own field",
        "i1: label structure ['notice', 'headline'] dropped: the axis takes one value, and one_liner came first",
    ]


@pytest.mark.parametrize("labels, reason", [
    ({"mood": ["wry"]}, "unknown label axis mood"),
    ({"audience": ["unknown"]}, "unknown label axis audience"),
    ({"mechanism": ["pun"]}, "labels ['pun'] are not mechanism values"),
    ({"target": ["the boss"]}, "labels ['the boss'] are not target values"),
    ({"structure": ["one_liner", "sonnet"]}, "labels ['sonnet'] are not structure values"),  # dropped later, checked first
    ({"register": ["acoustically_deadpan"]}, "evidence that was not processed"),
])
def test_a_label_outside_the_ontology_still_refuses_the_interpretation(scripted, labels, reason):
    # the misplaced target label is a slip on its own; beside a real fault it changes nothing and leaves no note
    _, deps = scripted(_payload(labels_by_axis={"target": ["self"], **labels}))
    assert reason in _refusal(analyse(make_request(context=ONE), deps))


def test_a_refused_interpretation_leaves_no_note_beside_one_that_survives(scripted):
    pl = _payload("provided_facts[0]")
    pl["interpretations"].append({**_payload(..., labels_by_axis={"mechanism": ["pun"], "target": ["self"]})["interpretations"][0],
                                  "id": "i2", "is_main": False})
    _, deps = scripted(pl)
    res = analyse(make_request(context=ONE), deps)
    assert [i.id for i in res.interpretations] == ["i1"] and res.limitations == []
    assert [d.source_ref for d in res.context_dependencies] == ["0"]


# --- what the model is told before it answers


def _schema():
    return candidate_tool_schema()["input_schema"]


def _breaks_schema(payload):
    return [e.message for e in jsonschema.Draft202012Validator(_schema()).iter_errors(payload)]


def test_schema_lists_each_label_axis_as_the_validator_holds_it():
    tax = load_taxonomy()
    labels = _schema()["$defs"]["CandidateInterpretation"]["properties"]["labels_by_axis"]
    assert labels["additionalProperties"] is False and "target" not in labels["properties"]
    assert list(labels["properties"]) == tax.label_axes()
    for axis, s in labels["properties"].items():
        assert set(s["items"]["enum"]) == tax.values(axis) - set(tax.modality_restricted)
        assert s.get("maxItems") == (None if tax.is_multi(axis) else 1)


def test_every_label_the_schema_offers_is_accepted(scripted):
    axes = _schema()["$defs"]["CandidateInterpretation"]["properties"]["labels_by_axis"]["properties"]
    offers = [{a: s["items"]["enum"]} for a, s in axes.items() if "maxItems" not in s]
    offers += [{a: [v]} for a, s in axes.items() if "maxItems" in s for v in s["items"]["enum"]]
    for labels in offers:
        payload = _payload(labels_by_axis=labels)
        assert _breaks_schema(payload) == []
        _, deps = scripted(payload)
        res = analyse(make_request(context=ONE), deps)
        assert res.interpretations[0].labels_by_axis == labels and res.limitations == []


def test_schema_asks_where_a_claim_about_the_request_comes_from():
    def claim(kind, **ref):
        return {**good_payload(), "interpretations": [{**good_payload()["interpretations"][0],
                                                       "context_claims": [{"claim": "c", "source_kind": kind, **ref}]}]}

    for kind, ref in [("provided_fact", "0"), ("earlier_turn", "t0")]:
        assert _breaks_schema(claim(kind, source_ref=ref)) == []
        assert _breaks_schema(claim(kind)) and _breaks_schema(claim(kind, source_ref=None)) and _breaks_schema(claim(kind, source_ref=""))
    for kind in ("linguistic", "topical", "cultural", "interpersonal", "visual", "acoustic"):
        assert _breaks_schema(claim(kind)) == [] and _breaks_schema(claim(kind, source_ref="a note")) == []
    assert _breaks_schema(claim("rumour"))
    fact = next(s for s in _schema()["$defs"]["ContextClaim"]["anyOf"] if s["properties"]["source_kind"]["enum"] == ["provided_fact"])
    assert "counting from 0" in fact["properties"]["source_ref"]["description"]


def test_schema_says_what_missing_context_is_for():
    """Callers read anything in missing_context as "this does not work on its own". While the schema said only "a list
    of strings", replies used it for whatever they had not been told ("speaker, setting and audience") on nearly every
    line, the ones that worked included, so every line a caller checked came back as one that needs explaining."""
    fields = _schema()["properties"]
    missing, limits = fields["missing_context"], fields["limitations"]
    assert missing["type"] == limits["type"] == "array" and missing["items"] == {"type": "string"}
    assert "before this reading works" in missing["description"] and "Empty when the text works" in missing["description"]
    assert "go in limitations" in missing["description"] and "not told" in limits["description"]


@pytest.mark.parametrize("missing", [[], ["Who Dave is, which the joke turns on."]])
def test_what_a_reply_says_is_missing_reaches_the_caller_as_it_was_said(scripted, missing):
    # the description asks for less; nothing here empties the list, so a line that does need explaining still says so
    note = "The speaker is not named; the reading does not depend on it."
    _, deps = scripted({**good_payload(), "missing_context": missing, "limitations": [note]})
    res = analyse(make_request(), deps)
    assert res.missing_context == missing and note in res.limitations


def test_schema_is_what_control_center_takes():
    """Control Center's humour route takes these three keys and no other, a description of up to 500 characters and
    a schema of up to 30,000. The model's own API refuses a schema whose top level is a choice."""
    tool = candidate_tool_schema()
    assert set(tool) == {"name", "description", "input_schema"} and tool["name"] == "submit_analysis"
    assert len(tool["description"]) <= 500
    assert len(json.dumps(tool["input_schema"], separators=(",", ":"), ensure_ascii=False)) <= 30_000
    assert tool["input_schema"]["type"] == "object" and not {"anyOf", "oneOf", "allOf"} & set(tool["input_schema"])
    jsonschema.Draft202012Validator.check_schema(tool["input_schema"])


def test_one_call_through_control_center_is_enough(monkeypatch):
    monkeypatch.setenv("HUMOUR_ENGINE_CC_CALLER", "content-engine")
    bodies = []

    def transport(url, body):
        bodies.append(body)
        reply = _payload("provided_facts[0]", labels_by_axis={"mechanism": ["ambiguity"], "target": ["self", "behaviour"]})
        return 200, {"ok": True, "payload": reply, "usage": {"input_tokens": 10, "output_tokens": 5}}

    req = make_request(context=ONE, budget={"max_model_calls": 1},
                       provider_policy={"allowed_provider_ids": ["controlcenter"], "allow_external_inference": True})
    res = analyse(req, EngineDeps(providers={"controlcenter": ControlCenterProvider(transport=transport)}))
    assert res.status.value == "complete" and res.comic_reading.value == "supported" and res.usage.calls == 1
    assert len(bodies) == 1 and bodies[0]["tool"] == candidate_tool_schema()
