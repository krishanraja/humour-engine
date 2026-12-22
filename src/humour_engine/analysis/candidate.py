"""The structured shape a provider must return. Validated strictly before any use."""

from __future__ import annotations

import typing
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from humour_engine.contracts.base import Strict

PROMPT_VERSION = "comprehension-v1"


class QuoteRef(Strict):
    segment_id: str
    quote: str = Field(min_length=1)
    start: int | None = Field(default=None, ge=0)
    occurrence: int | None = Field(default=None, ge=0)


class ContextClaim(Strict):
    claim: str
    source_kind: Literal[
        "linguistic", "topical", "cultural", "interpersonal", "earlier_turn", "visual", "acoustic", "provided_fact"
    ]
    source_ref: str | None = None
    required: bool = False

    @field_validator("source_ref", mode="before")
    @classmethod
    def _number_as_text(cls, v: Any) -> Any:
        """A fact is cited by its number, so a reply may write 0 for "0". That is the same citation, not malformed
        output, which would cost the whole reply."""
        return str(v) if isinstance(v, int) and not isinstance(v, bool) else v


class CandidateTarget(Strict):
    subject: str | None = None
    target: Literal[
        "self", "other_person", "behaviour", "situation", "institution", "convention", "fictional_person", "none", "unknown"
    ] = "unknown"
    perspective: str | None = None


class CandidateIntent(Strict):
    whose_intent: str
    basis: Literal["direct_declaration", "second_hand_report", "inference"]
    statement: str


class CandidateInterpretation(Strict):
    id: str
    literal_reading: str
    supported_reading: str | None = None
    reported_intent: CandidateIntent | None = None
    structure_kind: str | None = None
    expectations: list[str] = Field(default_factory=list)
    triggers: list[str] = Field(default_factory=list)
    connecting_logic: str | None = None
    labels_by_axis: dict[str, list[str]] = Field(default_factory=dict)
    target: CandidateTarget = Field(default_factory=CandidateTarget)
    evidence: list[QuoteRef] = Field(default_factory=list)
    context_claims: list[ContextClaim] = Field(default_factory=list)
    counterevidence: list[str] = Field(default_factory=list)
    alternatives: list[str] = Field(default_factory=list)
    model_score: float | None = Field(default=None, ge=0, le=1)
    is_main: bool = False


class CandidateAttempt(Strict):
    status: Literal["reported", "supported_inference", "not_established"]
    evidence: list[QuoteRef] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class Candidate(Strict):
    comic_reading: Literal["supported", "not_supported", "ambiguous", "insufficient_context"]
    humour_attempt: CandidateAttempt
    interpretations: list[CandidateInterpretation] = Field(default_factory=list, max_length=6)
    missing_context: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class Critique(Strict):
    unsupported_assumptions: list[str] = Field(default_factory=list)
    missed_alternatives: list[str] = Field(default_factory=list)
    false_evidence: list[str] = Field(default_factory=list)


def _model_in(annotation: Any) -> type[BaseModel] | None:
    """The contract model an annotation holds directly or as one of its options (`X | None`), if any."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    if typing.get_origin(annotation) in (list, dict):
        return None
    return next((a for a in typing.get_args(annotation) if isinstance(a, type) and issubclass(a, BaseModel)), None)


def _prune_value(value: Any, annotation: Any, path: str, dropped: list[str]) -> Any:
    origin = typing.get_origin(annotation)
    if origin is list and isinstance(value, list):
        (item,) = typing.get_args(annotation) or (Any,)
        return [_prune_value(v, item, f"{path}[{i}]", dropped) for i, v in enumerate(value)]
    if origin is dict and isinstance(value, dict):
        args = typing.get_args(annotation)
        item = args[1] if len(args) == 2 else Any
        return {k: _prune_value(v, item, f"{path}.{k}", dropped) for k, v in value.items()}
    model = _model_in(annotation)
    if model is not None and isinstance(value, dict):
        return _prune(value, model, path, dropped)
    return value


def _prune(payload: dict, model: type[BaseModel], path: str, dropped: list[str]) -> dict:
    fields = model.model_fields
    out = {}
    for key, value in payload.items():
        where = f"{path}.{key}" if path else str(key)
        if key in fields:
            out[key] = _prune_value(value, fields[key].annotation, where, dropped)
        else:
            dropped.append(where)
    return out


def prune_unknown_keys(payload: Any, model: type[BaseModel] = Candidate) -> tuple[Any, list[str]]:
    """The provider's output with only the keys `model` names, and the paths of the keys dropped.

    The contracts forbid extra keys, so one stray key a model adds (an interpretation's `mechanism`) failed the
    whole read as malformed output, and with a one-call budget there is no repair pass. Only keys the schema does
    not name are dropped, recursing into nested models, lists and dicts; nothing is added, renamed or filled in,
    and every value the schema does name is still validated in full.
    """
    if not isinstance(payload, dict):
        return payload, []
    dropped: list[str] = []
    return _prune(payload, model, "", dropped), dropped
