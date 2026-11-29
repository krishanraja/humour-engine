"""Execute the approved bounded live run (evals/protocols/live_run_plan.json).

Every plan item is read by the three systems the plan names, on the same provider and model:
  plain     PLAIN_SYSTEM, no ontology, no retrieval
  ontology  SYSTEM with the ontology, no retrieval
  engine    SYSTEM with the ontology and card retrieval (no second assessment: the plan allows
            two calls per item and system, the first call and one repair)
Requests are built the way the plan was: a diagnostic case through case_request, an iSarcasm text
as one focus segment. Every call goes through analyse(), so grounding validation and the one
repair are the engine's own. A counter stops the run at the plan's max_calls; nothing past it runs.

Writes the report (every output and the mechanical signals the plan names), a blinded judging
packet for human evaluation, and the key to the blinding in a separate file.
"""

from __future__ import annotations

import json
import random
import statistics
import time
from datetime import UTC, datetime
from pathlib import Path

from humour_engine.analysis.candidate import QuoteRef
from humour_engine.analysis.core import EngineDeps, analyse
from humour_engine.analysis.text import SpanError
from humour_engine.analysis.validate import EvidenceBook
from humour_engine.contracts.analysis import (
    AnalysisRequest,
    Budget,
    ProviderPolicy,
    Segment,
    TaskName,
)
from humour_engine.evaluation.diagnostics import case_request, load_cases
from humour_engine.models.providers import Provider, ProviderResponse, ProviderUnavailable

SYSTEMS = ("plain", "ontology", "engine")


class CallCapReached(ProviderUnavailable):
    def __init__(self, cap: int):
        super().__init__("run_call_cap", f"the plan's max_calls ({cap}) is reached; no further calls", retryable=False)


class CountingProvider:
    """Wraps a provider: counts every call against the run's cap, refuses once it is reached,
    and keeps the raw payloads of the current item for the valid-span count."""

    def __init__(self, inner: Provider, max_calls: int):
        self.inner = inner
        self.caps = inner.caps
        self.max_calls = max_calls
        self.calls = 0
        self.payloads: list[dict] = []
        self.latencies_ms: list[int] = []

    def interpret(self, system: str, user: str, tool: dict, max_output_tokens: int) -> ProviderResponse:
        if self.calls >= self.max_calls:
            raise CallCapReached(self.max_calls)
        self.calls += 1
        t0 = time.monotonic()
        try:
            resp = self.inner.interpret(system, user, tool, max_output_tokens)
        finally:
            self.latencies_ms.append(int((time.monotonic() - t0) * 1000))
        self.payloads.append(resp.payload)
        return resp


def item_request(item: dict, cases: dict[str, dict], provider_id: str, max_output_tokens: int) -> AnalysisRequest:
    budget = Budget(max_model_calls=2, max_input_tokens=60_000, max_output_tokens=2 * max_output_tokens)
    case = cases.get(item["item"])
    if case is not None:
        req = case_request(case, [provider_id], allow_external=True)
        return req.model_copy(update={"budget": budget})
    text = " ".join(item["texts"])
    return AnalysisRequest(
        request_id=f"live:{item['item']}"[:128],
        focus_segment_ids=["t1"],
        segments=[Segment(segment_id="t1", text=text, sequence=1)],
        tasks=[TaskName.comprehension],
        provider_policy=ProviderPolicy(allowed_provider_ids=[provider_id], allow_external_inference=True),
        budget=budget,
    )


def _quotes(payload: dict) -> list[dict]:
    out = []
    if not isinstance(payload, dict):
        return out
    for i in payload.get("interpretations") or []:
        if isinstance(i, dict):
            out += [q for q in i.get("evidence") or [] if isinstance(q, dict)]
    ha = payload.get("humour_attempt")
    if isinstance(ha, dict):
        out += [q for q in ha.get("evidence") or [] if isinstance(q, dict)]
    return out


def span_counts(payload: dict | None, req: AnalysisRequest) -> tuple[int, int]:
    """(quotes proposed, quotes that resolve to exact characters of the named segment)."""
    if payload is None:
        return 0, 0
    book = EvidenceBook(req.all_segments())
    proposed = valid = 0
    for q in _quotes(payload):
        proposed += 1
        try:
            book.resolve(QuoteRef.model_validate(q))
            valid += 1
        except (SpanError, ValueError, KeyError):
            continue
    return proposed, valid


def _pct(xs: list[int], p: float) -> int | None:
    if not xs:
        return None
    s = sorted(xs)
    return s[min(len(s) - 1, max(0, round(p * (len(s) - 1))))]


def signals(rows: list[dict], latencies: dict[str, list[int]]) -> dict:
    out = {}
    for sysname in SYSTEMS:
        rs = [r for r in rows if r["system"] == sysname]
        reph = [r for r in rs if r.get("expect") == "not_supported"]
        sarc = [r for r in rs if r.get("expect") == "supported"]
        proposed = sum(r["spans_proposed"] for r in rs)
        valid = sum(r["spans_valid"] for r in rs)
        calls = sum(r["calls"] for r in rs)
        failed = sum(1 for r in rs if r["schema_failed"])
        first_failed = sum(1 for r in rs if r["schema_failed"] or r["repairs"] > 0)
        lat = latencies.get(sysname, [])
        out[sysname] = {
            "items_run": len(rs),
            "calls": calls,
            "rephrase_not_supported": {"n": len(reph), "not_supported": sum(1 for r in reph if r["comic_reading"] == "not_supported")},
            "sarcastic_supported": {"n": len(sarc), "supported": sum(1 for r in sarc if r["comic_reading"] == "supported")},
            "valid_span_rate": (valid / proposed) if proposed else None,
            "spans": {"proposed": proposed, "valid": valid},
            "schema_failure_rate_first_call": (first_failed / len(rs)) if rs else None,
            "schema_failure_rate_after_repair": (failed / len(rs)) if rs else None,
            "schema_failures": {"first_call": first_failed, "after_repair": failed},
            "repairs": sum(r["repairs"] for r in rs),
            "statuses": {s: sum(1 for r in rs if r["status"] == s) for s in sorted({r["status"] for r in rs})},
            "latency_ms_p50": _pct(lat, 0.5),
            "latency_ms_p95": _pct(lat, 0.95),
            "latency_ms_mean": int(statistics.mean(lat)) if lat else None,
        }
    return out


SCHEMA_CODES = {"provider_schema_invalid", "malformed_output"}


def run_plan(plan: dict, provider: Provider, *, limit_items: int | None = None, max_calls: int | None = None,
             progress=None, checkpoint=None, stop_after_cli_errors: int = 5) -> dict:
    """Run the plan. `checkpoint(report)` is called after every output, so a run cut short still leaves
    its report. The run stops at the call cap, or after `stop_after_cli_errors` CLI failures in a row
    (a usage limit or a lost login), rather than spending calls on certain failures."""
    cap = min(plan["max_calls"], max_calls) if max_calls is not None else plan["max_calls"]
    counter = CountingProvider(provider, cap)
    pid = provider.caps.provider_id
    cases = {c["id"]: c for c in load_cases()}
    items = plan["items"][:limit_items] if limit_items else plan["items"]
    held_out = {t for it in plan["items"] for t in it["texts"]}
    held_out |= {s["text"] for c in cases.values() for s in c["request"]["segments"]}
    max_out = int(plan.get("max_output_tokens", 0) / max(plan["max_calls"], 1)) or 1500
    rows: list[dict] = []
    latencies: dict[str, list[int]] = {s: [] for s in SYSTEMS}
    stopped = None
    cli_errors_in_a_row = 0
    started = datetime.now(UTC).isoformat()

    def report() -> dict:
        return _report(plan, provider, counter, cap, rows, latencies, stopped, started)

    for item in items:
        if stopped:
            break
        req = item_request(item, cases, pid, max_out)
        for sysname in SYSTEMS:
            if counter.calls >= cap:
                stopped = f"max_calls {cap} reached"
                break
            deps = EngineDeps(providers={pid: counter}, prompt_variant=sysname, retrieval_blocklist=held_out,
                              second_assessment="off")
            before_calls, before_lat = counter.calls, len(counter.latencies_ms)
            counter.payloads = []
            res = analyse(req, deps)
            calls = counter.calls - before_calls
            latencies[sysname] += counter.latencies_ms[before_lat:]
            last = counter.payloads[-1] if counter.payloads else None
            proposed, valid = span_counts(last, req)
            codes = list(dict.fromkeys([e.code for t in res.task_results for e in t.errors] + [e.code for e in res.errors]))
            row = {
                "item": item["item"],
                "family": item.get("family"),
                "expect": item.get("expect"),
                "texts": item["texts"],
                "system": sysname,
                "status": res.status.value,
                "comic_reading": res.comic_reading.value if res.comic_reading else None,
                "calls": calls,
                "repairs": max(0, calls - 1),
                "schema_failed": any(c in SCHEMA_CODES for c in codes),
                "error_codes": codes,
                "spans_proposed": proposed,
                "spans_valid": valid,
                "usage": res.usage.model_dump(mode="json"),
                "raw_payloads": list(counter.payloads),
                "result": res.model_dump(mode="json"),
            }
            rows.append(row)
            cli_errors_in_a_row = cli_errors_in_a_row + 1 if "provider_cli_error" in codes else 0
            if "run_call_cap" in codes:
                stopped = f"max_calls {cap} reached"
            elif cli_errors_in_a_row >= stop_after_cli_errors:
                stopped = f"{cli_errors_in_a_row} provider CLI failures in a row: " + next(
                    (e.message for t in res.task_results for e in t.errors), "")[:200]
            if progress:
                progress(row, counter.calls, cap)
            if checkpoint:
                checkpoint(report())
            if stopped:
                break
    return report()


def _report(plan, provider, counter, cap, rows, latencies, stopped, started) -> dict:
    pid = provider.caps.provider_id
    return {
        "run": "live-run",
        "started": started,
        "finished": datetime.now(UTC).isoformat(),
        "plan_model": plan.get("model"),
        "provider": pid,
        "model": provider.caps.model,
        "systems": list(SYSTEMS),
        "max_calls": cap,
        "calls_made": counter.calls,
        "items_planned": len(plan["items"]),
        "items_attempted": len({r["item"] for r in rows}),
        "stopped": stopped,
        "conditions": {
            "transport": "Claude Code CLI (claude -p) on the subscription; the tool schema is sent with the request "
                         "and the reply validated locally, not forced tool use" if pid == "claudecode" else pid,
            "second_assessment": "off",
            "calls_per_item_and_system": "first call plus at most one repair",
            "retrieval_blocklist": "every plan text and diagnostic text, so no card example is a test item",
        },
        "mechanical_signals": signals(rows, latencies),
        "outputs": rows,
    }


def _summary_line(row: dict) -> str:
    res = row["result"]
    if res.get("comic_reading") is None:
        return f"No reading (status {row['status']}; {', '.join(row['error_codes']) or 'no error code'})."
    lines = [f"Verdict: {res['comic_reading']}"]
    for i in res.get("interpretations") or []:
        mech = ", ".join((i.get("labels_by_axis") or {}).get("mechanism", [])) or "none given"
        lines.append(f"- Reading{' (main)' if i.get('is_main') else ''}: {i.get('supported_reading') or i.get('literal_reading')}")
        lines.append(f"  Mechanism: {mech}")
        if i.get("connecting_logic"):
            lines.append(f"  Why: {i['connecting_logic']}")
    for e in (res.get("evidence") or [])[:6]:
        lines.append(f"- Evidence: \"{e.get('exact_text', '')}\"")
    return "\n".join(lines)


def judging_packet(report: dict, seed: int = 29) -> tuple[str, dict]:
    """A Markdown packet with system names hidden behind A/B/C (shuffled per item) and the key."""
    rng = random.Random(seed)
    by_item: dict[str, list[dict]] = {}
    order: list[str] = []
    for r in report["outputs"]:
        if r["item"] not in by_item:
            order.append(r["item"])
            by_item[r["item"]] = []
        by_item[r["item"]].append(r)
    key: dict[str, dict[str, str]] = {}
    md = [
        "# Live run 2026-11-29: human judging packet",
        "",
        "Each item shows the text, then up to three readings labelled A, B and C. The labels are shuffled per item;",
        "the key is in a separate file, so open it only after judging. For each reading, mark: essential elements",
        "covered (yes, partly, no), any unsupported claim (yes or no), and whether a neutral text was read as a joke.",
        "",
    ]
    for n, item in enumerate(order, 1):
        rows = by_item[item]
        rng.shuffle(rows)
        key[item] = {}
        md += [f"## {n}. Item `{item}`", "", "Text:", ""]
        md += [f"> {t}" for t in rows[0]["texts"]]
        md.append("")
        for label, r in zip("ABC", rows, strict=False):
            key[item][label] = r["system"]
            md += [f"### {label}", "", _summary_line(r), "",
                   "Essential elements covered: [ ] yes [ ] partly [ ] no  ",
                   "Unsupported claim: [ ] yes [ ] no  ",
                   "Neutral read as a joke: [ ] yes [ ] no [ ] not applicable", ""]
    return "\n".join(md) + "\n", {"seed": seed, "key": key}


def write_outputs(report: dict, out_dir: Path, stem: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    p_report = out_dir / f"{stem}.json"
    p_report.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    packet, key = judging_packet(report)
    p_pack = out_dir / f"{stem}-judging.md"
    p_pack.write_text(packet)
    p_key = out_dir / f"{stem}-judging-key.json"
    p_key.write_text(json.dumps(key, indent=1, ensure_ascii=False) + "\n")
    return [p_report, p_pack, p_key]
