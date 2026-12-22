"""Score a filled judging packet: the North Star reading (docs/NORTH_STAR.md).

Mechanism accuracy is the share of all items whose reading a person marked "Right mechanism: yes". "Partly" is not
right; it is reported on its own. An item where a system returned no reading stays in that system's denominator as not
right (docs/evaluation_protocol.md, Denominators). The number is the engine minus the plain-prompt baseline, paired by
item, with a 95% interval from resampling item families, because a text and its rephrase are not independent.
No model call, and no reading at all from a packet with a question left open.
"""

from __future__ import annotations

import random
import re

from humour_engine.evaluation.live_run import NO_READING, QUESTIONS, SYSTEMS

_BOX = re.compile(r"\[([^\]]*)\]\s*([a-z ]+?)\s*(?=\[|$)")


class PacketError(ValueError):
    pass


def read_packet(text: str) -> dict[tuple[str, str], dict[str, str | None] | None]:
    """{(item number, label): {question: answer or None}}, or None where no reading was returned."""
    out: dict[tuple[str, str], dict[str, str | None] | None] = {}
    for block in re.split(r"(?m)^### ", text)[1:]:
        head, _, body = block.partition("\n")
        m = re.fullmatch(r"(\d+)([ABC])", head.strip())
        if not m:
            raise PacketError(f"'### {head.strip()}' is not a reading of this packet")
        where = (m[1], m[2])
        if where in out:
            raise PacketError(f"reading {m[1]}{m[2]} appears twice")
        if NO_READING in body:
            out[where] = None
            continue
        answers: dict[str, str | None] = {}
        for name, (title, allowed) in QUESTIONS.items():
            # The last such line is the question; a quoted text above it could hold the same words.
            lines = [ln for ln in body.splitlines() if ln.startswith(f"{title}: [")]
            if not lines:
                raise PacketError(f"reading {m[1]}{m[2]} has lost its '{title}' line")
            ticked = [word.strip() for mark, word in _BOX.findall(lines[-1].split(":", 1)[1].strip()) if mark.strip()]
            if len(ticked) > 1 or any(t not in allowed for t in ticked):
                raise PacketError(f"reading {m[1]}{m[2]}, '{title}': tick one of {', '.join(allowed)}")
            answers[name] = ticked[0] if ticked else None
        out[where] = answers
    return out


def _interval(diffs: dict[str, list[float]], draws: int, seed: int) -> list[float]:
    rng = random.Random(seed)
    families = sorted(diffs)
    means = []
    for _ in range(draws):
        picked = [d for f in rng.choices(families, k=len(families)) for d in diffs[f]]
        means.append(sum(picked) / len(picked))
    means.sort()
    return [round(100 * means[round(q * (draws - 1))], 1) for q in (0.025, 0.975)]


def score(packet: str, key: dict, *, draws: int = 5000, seed: int = 7) -> dict:
    marks = read_packet(packet)
    items = key["key"]
    expected = {(n, label) for n, it in items.items() for label in it["labels"]}
    if set(marks) != expected:
        odd = sorted(f"{n}{label}" for n, label in set(marks) ^ expected)
        raise PacketError(f"the packet and the key do not hold the same readings: {', '.join(odd[:10])}")
    for n, it in items.items():
        if sorted(it["labels"].values()) != sorted(SYSTEMS):
            raise PacketError(f"item {n} was not read by every system, so it cannot be paired")
    unmarked = [f"{n}{label}" for (n, label), a in sorted(marks.items(), key=lambda kv: (int(kv[0][0]), kv[0][1]))
                if a is not None and a["mechanism"] is None]
    if unmarked:
        raise PacketError(f"{len(unmarked)} readings have no 'Right mechanism' answer: {', '.join(unmarked[:10])}"
                          + (" ..." if len(unmarked) > 10 else ""))
    systems = {s: {"items": 0, "right": 0, "partly": 0, "wrong": 0, "no_reading": 0} for s in SYSTEMS}
    diffs: dict[str, list[float]] = {}
    lenient: list[float] = []
    for n, it in items.items():
        right, half = {}, {}
        for label, system in it["labels"].items():
            answer = marks[(n, label)]
            said = "no_reading" if answer is None else {"yes": "right", "partly": "partly", "no": "wrong"}[answer["mechanism"]]
            systems[system]["items"] += 1
            systems[system][said] += 1
            right[system] = float(said == "right")
            half[system] = right[system] + 0.5 * (said == "partly")
        diffs.setdefault(it["family"], []).append(right["engine"] - right["plain"])
        lenient.append(half["engine"] - half["plain"])
    for counts in systems.values():
        counts["accuracy"] = round(100 * counts["right"] / counts["items"], 1)
    every = [d for ds in diffs.values() for d in ds]
    low, high = _interval(diffs, draws, seed)
    return {
        "metric": "human-judged mechanism accuracy, engine minus plain prompt, percentage points",
        "value": round(100 * sum(every) / len(every), 1),
        "ci95": [low, high],
        "interval_excludes_zero": low > 0 or high < 0,
        "value_with_partly_as_half": round(100 * sum(lenient) / len(lenient), 1),
        "items": len(items),
        "families": len(diffs),
        "systems": systems,
        "note": "These items are the live run's. docs/NORTH_STAR.md names the sealed family-grouped set; Krish decides whether these count.",
    }
