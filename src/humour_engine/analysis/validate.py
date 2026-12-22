"""Deterministic validation of a provider candidate into grounded result objects.

An interpretation that cites missing evidence, uses labels outside the ontology,
claims unobserved modalities or makes psychological claims about a person is
rejected with a visible error. It is never quietly repaired.

A slip of form is not a lack of grounding, so it does not cost the reading: a
supplied fact cited by the right number in another notation (`fact_index`), and a
valid label in the wrong place or one too many. Anything dropped or filled in on
the way is named in `limitations`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from humour_engine.analysis.candidate import Candidate, CandidateInterpretation, QuoteRef
from humour_engine.analysis.text import SpanError, resolve_span
from humour_engine.contracts.analysis import (
    ComicReading,
    ContextBlock,
    ContextDependency,
    EngineError,
    Evidence,
    HumourAttempt,
    Interpretation,
    Modality,
    ReportedIntent,
    Segment,
    TargetSubject,
    TaskName,
    Uncertainty,
)
from humour_engine.taxonomy import Taxonomy

UNOBSERVED_MODALITY = re.compile(
    r"\b(tone of voice|vocal(ly)?|intonation|prosod\w*|facial expression|eye[- ]roll\w*|audience laugh\w*|"
    r"(he|she|they|speaker) laugh(ed|s)|deadpan delivery|pause[sd]? before|gestur\w+)\b",
    re.I,
)
PSYCH_CLAIM = re.compile(
    r"\b(narcissis\w*|depress\w*|insecur\w*|low self[- ]esteem|mental (illness|health|disorder)|"
    r"personality (disorder|trait)|psychopath\w*|sociopath\w*|self[- ]defeating (person|personality|trait)|"
    r"(is|are) (an? )?(anxious|neurotic|bitter|hostile) (person|people|individual))\b",
    re.I,
)


# How a reply may write the number of a supplied fact. The model is shown the facts as one JSON list,
# `"provided_facts": [...]`, and the tool schema numbers them from 0, so each form names one place in that
# list and no other:
#   1                   the number by itself, which is what the schema asks for
#   #1                  the same number with a number sign in front
#   provided_facts[1]   the path of that item in the JSON the model was shown; a JSON path counts from 0
#   provided_fact[1]    the same path, with the list called by the claim's own source_kind
# A form that would have to be interpreted ("fact 1", "the first fact", two numbers, a quoted fact) is not here.
_FACT_NUMBER = re.compile(r"provided_facts?\[([0-9]{1,4})\]|#?([0-9]{1,4})")


def fact_index(source_ref: str | None, supplied: int) -> int | None:
    """Which of the `supplied` facts a provided_fact claim cites, counting from 0, or None when it cites none.

    An empty reference is a citation only when one fact was supplied: the claim already says it rests on a
    supplied fact, and there is no other fact it could mean. With two or more it would be a guess, so it is
    refused, as is a number past the end of the list in any notation.
    """
    ref = (source_ref or "").strip()
    if not ref:
        return 0 if supplied == 1 else None
    m = _FACT_NUMBER.fullmatch(ref)
    if m is None:
        return None
    n = int(m[1] or m[2])
    return n if n < supplied else None


@dataclass
class Validated:
    comic_reading: ComicReading
    humour_attempt: HumourAttempt
    interpretations: list[Interpretation]
    evidence: list[Evidence]
    context_dependencies: list[ContextDependency]
    missing_context: list[str]
    limitations: list[str] = field(default_factory=list)
    errors: list[EngineError] = field(default_factory=list)


class EvidenceBook:
    def __init__(self, segments: dict[str, Segment]):
        self.segments = segments
        self.items: list[Evidence] = []
        self._index: dict[tuple[str, int, int], str] = {}
        self.notes: list[str] = []

    def resolve(self, q: QuoteRef) -> tuple[str, int, int, str]:
        """Check a quote without registering it (nothing is kept if the caller is rejected)."""
        seg = self.segments.get(q.segment_id)
        if seg is None:
            raise SpanError(f"evidence cites unknown segment {q.segment_id}")
        start, end, note = resolve_span(seg.text, q.quote, q.start, q.occurrence)
        return q.segment_id, start, end, note

    def add(self, q: QuoteRef) -> str:
        return self.commit(self.resolve(q))

    def commit(self, resolved: tuple[str, int, int, str]) -> str:
        sid, start, end, note = resolved
        seg = self.segments[sid]
        if note:
            self.notes.append(f"{sid}: {note}")
        key = (sid, start, end)
        if key in self._index:
            return self._index[key]
        eid = f"ev{len(self.items) + 1}"
        self.items.append(
            Evidence(
                evidence_id=eid,
                segment_id=sid,
                modality=seg.modality,
                start=start,
                end=end,
                exact_text=seg.text[start:end],
            )
        )
        self._index[key] = eid
        return eid


def _text_fields(ci: CandidateInterpretation) -> str:
    parts = [ci.literal_reading, ci.supported_reading or "", ci.connecting_logic or ""]
    parts += ci.expectations + ci.triggers + ci.alternatives + ci.counterevidence
    if ci.target.perspective:
        parts.append(ci.target.perspective)
    return "\n".join(parts)


def validate_candidate(
    cand: Candidate,
    segments: dict[str, Segment],
    context: ContextBlock,
    tax: Taxonomy,
    processed_modalities: set[Modality],
) -> Validated:
    errors: list[EngineError] = []
    limitations: list[str] = []
    book = EvidenceBook(segments)
    deps: list[ContextDependency] = []
    interps: list[Interpretation] = []

    def err(code: str, msg: str) -> None:
        errors.append(EngineError(code=code, message=msg, task=TaskName.comprehension))

    for ci in cand.interpretations:
        problems: list[str] = []
        notes: list[str] = []  # slips of form set right below; they count only if the interpretation survives
        # labels
        clean_labels: dict[str, list[str]] = {}
        for axis, vals in ci.labels_by_axis.items():
            if axis not in tax.axes or axis in ("comic_reading", "audience"):
                problems.append(f"unknown label axis {axis}")
                continue
            bad = [v for v in vals if v not in tax.values(axis)]
            if bad:
                problems.append(f"labels {bad} are not {axis} values")
            for v in vals:
                needed = tax.modality_restricted.get(v)
                if needed and not (set(needed) & {m.value for m in processed_modalities}):
                    problems.append(f"label {v} requires {needed} evidence that was not processed")
            # Every value has now been held to the ontology, the ones about to be dropped included.
            if axis == "target":
                # not a label axis: the interpretation's own `target` field holds it, and is what callers read
                if vals:
                    notes.append(f"label target {vals} dropped: the target is read from the interpretation's own field")
                continue
            keep = len(vals) if tax.is_multi(axis) else 1  # the one the reply put first
            if vals[keep:]:
                notes.append(f"label {axis} {vals[keep:]} dropped: the axis takes one value, and {vals[0]} came first")
            clean_labels[axis] = vals[:keep]
        text = _text_fields(ci)
        if UNOBSERVED_MODALITY.search(text) and not ({Modality.audio, Modality.video} & processed_modalities):
            problems.append("claims an unobserved audio/visual observation from text-only input")
        if PSYCH_CLAIM.search(text):
            problems.append("makes a psychological or personality claim about a person")
        # evidence
        resolved_ev = []
        for q in ci.evidence:
            try:
                resolved_ev.append(book.resolve(q))
            except SpanError as e:
                problems.append(f"invalid evidence ({q.segment_id}): {e}")
        if ci.supported_reading and not resolved_ev:
            problems.append("a comic reading without any evidence span")
        # intent
        intent = None
        if ci.reported_intent is not None:
            ri = ci.reported_intent
            if ri.basis == "direct_declaration" and not (context.declared_intent and context.declared_intent_by == "speaker"):
                problems.append("claims a direct declaration of intent that was not supplied by the speaker")
            elif ri.basis == "second_hand_report" and not context.declared_intent:
                problems.append("claims a reported intent that was not supplied")
            else:
                intent = ReportedIntent(
                    whose_intent=ri.whose_intent,
                    reported_by=context.declared_intent_by or "engine",
                    basis=ri.basis,
                    statement=ri.statement,
                )
        # context claims
        pending_deps: list[dict] = []
        for cc in ci.context_claims:
            status, source_ref = "unverified", cc.source_ref
            if cc.source_kind == "earlier_turn":
                if cc.source_ref in segments:
                    status = "verified_in_input"
                else:
                    problems.append(f"earlier_turn claim cites missing segment {cc.source_ref}")
                    continue
            elif cc.source_kind == "provided_fact":
                n = fact_index(source_ref, len(context.provided_facts))
                if n is None:
                    problems.append("provided_fact claim does not cite a supplied fact index")
                    continue
                if not (source_ref or "").strip():
                    notes.append("a provided_fact claim named no fact: filled in as 0, the only fact supplied")
                status, source_ref = "supplied", str(n)
            elif cc.source_kind in ("visual", "acoustic"):
                wanted = Modality.image if cc.source_kind == "visual" else Modality.audio
                if wanted not in processed_modalities:
                    problems.append(f"{cc.source_kind} context claimed but that modality was not processed")
                    continue
            else:
                status = "assumed"
            pending_deps.append(
                dict(claim=cc.claim, source_kind=cc.source_kind, source_ref=source_ref, required=cc.required,
                     verification_status=status)
            )
        if problems:
            # nothing from a rejected interpretation (spans, claims) reaches the result
            err("interpretation_rejected", f"{ci.id}: " + "; ".join(problems))
            continue
        limitations += [f"{ci.id}: {n}" for n in notes]
        ev_ids = [book.commit(r) for r in resolved_ev]
        claim_refs: list[str] = []
        for d in pending_deps:
            did = f"ctx{len(deps) + 1}"
            deps.append(ContextDependency(id=did, **d))
            claim_refs.append(did)
        interps.append(
            Interpretation(
                id=ci.id,
                literal_reading=ci.literal_reading,
                supported_reading=ci.supported_reading,
                reported_intent=intent,
                structure_kind=ci.structure_kind,
                expectations=ci.expectations,
                triggers=ci.triggers,
                connecting_logic=ci.connecting_logic,
                labels_by_axis=clean_labels,
                target_and_subject=TargetSubject(**ci.target.model_dump()),
                evidence_refs=ev_ids,
                contextual_claim_refs=claim_refs,
                counterevidence=ci.counterevidence,
                alternatives=ci.alternatives,
                uncertainty=Uncertainty(
                    score=ci.model_score,
                    score_kind="uncalibrated_model_score" if ci.model_score is not None else "unknown",
                ),
                is_main=ci.is_main,
            )
        )

    # attempt
    att_refs: list[str] = []
    for q in cand.humour_attempt.evidence:
        try:
            att_refs.append(book.add(q))
        except SpanError as e:
            err("attempt_evidence_invalid", str(e))
    att_status = cand.humour_attempt.status
    if att_status == "reported" and not context.declared_intent:
        err("attempt_not_reported", "humour attempt marked reported but no declaration was supplied; downgraded")
        att_status = "supported_inference" if att_refs else "not_established"
    attempt = HumourAttempt(status=att_status, evidence_refs=att_refs, limitations=cand.humour_attempt.limitations)

    # reading consistency
    reading = ComicReading(cand.comic_reading)
    comic = [i for i in interps if i.supported_reading]
    if reading == ComicReading.supported and not comic:
        err("reading_unsupported", "comic reading 'supported' but no grounded comic interpretation survived validation")
        reading = ComicReading.ambiguous if cand.interpretations else ComicReading.insufficient_context
        limitations.append("comic_reading downgraded because no grounded interpretation survived validation")
    if reading == ComicReading.ambiguous:
        if any(i.is_main for i in interps):
            err("ambiguous_with_main", "ambiguous reading declared a main interpretation; main flag removed")
            for i in interps:
                i.is_main = False
    if reading == ComicReading.supported and len(comic) > 1 and not any(i.is_main for i in comic):
        limitations.append("several comic readings supported; none declared main")
    limitations += book.notes
    return Validated(
        comic_reading=reading,
        humour_attempt=attempt,
        interpretations=interps,
        evidence=book.items,
        context_dependencies=deps,
        missing_context=cand.missing_context,
        limitations=limitations + cand.limitations,
        errors=errors,
    )
