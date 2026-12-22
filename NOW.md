---
repo: krishanraja/humour-engine
product: humour-engine (the fleet's one definition of humour)
as_of: 2026-12-22
head: abbf5b0
lifecycle: building
production_url: none
state_doc: README.md
history_log: docs/history/LOG.md
truth_files: [docs/NORTH_STAR.md]
authority_order: [AGENTS.md, docs/NORTH_STAR.md, README.md, docs/operator_runbook.md, docs/evaluation_protocol.md]
steward: https://github.com/krishanraja/ai-harness/blob/main/docs/steward/RUNBOOK.md
---

# humour-engine: where it is right now

## What it is

The fleet's one definition of humour: ontology, pattern cards, prompts and validators, and an engine that reads text or a conversation into readings, mechanisms, evidence, context and uncertainty.

## Who it is for and why it matters for Mindmake

It is for the fleet's content and growth engines and Krish's own sessions, not a buyer. It tells them why a line lands, on which words and with what context, before a stranger sees it. What it can show a Mindmake buyer, once judged: whether a written definition beats a plain prompt, measured by a person.

## Where it is right now (as of 2026-12-22)

<!-- north-star-state {"week_of":null,"week_target":null,"current":null,"current_as_of":null,"current_source":"evals/ human evaluation of the bounded live run","urgency":4,"urgency_reason":"not measured yet"} --> **North Star number: U4, far behind.** Human-judged mechanism accuracy on the sealed family-grouped set: the engine minus the plain-prompt baseline: not measured yet, on the way to 10 percentage points by 22 February 2027. Measuring it is the first job.

- The judging packet can give the North Star number, and it waits for a person. Every one of the 152 readings asks "right mechanism: yes, partly, no", nothing in the packet shows which system spoke, and `humour evaluate score-judging` turns the filled packet into engine minus plain with its 95% interval. The number is still not measured: nobody has judged. The older line below that says the packet cannot give the number no longer holds. (2026-12-22)
- **The gap: the model has run and nobody has judged it.** The one approved live run finished on 29 November: 55 items through three systems, 165 calls of a possible 330, 13 outputs refused by the validators. Until a person marks the readings, comprehension stays unproven. (2026-12-21)
- **The judging packet cannot give the North Star number yet.** It asks about essential elements, unsupported claims and false jokes, but never whether the mechanism is right. It also shows a mechanism field that only some systems fill, which gives away part of the blinding. Both can be fixed from the saved report with no new model call. (2026-12-21)
- **Working today:** text and conversation analysis with evidence spans, compare, profile fit, and counterfactuals on supplied variants, through the CLI, loopback HTTP and MCP. Other repositories import `humour_engine.concept` (contract 1.0) or call Control Center's humour route. 141 tests pass and 1 is skipped (run 2026-12-21).
- **Measured:** only the local style classifier, on 202 sealed texts: macro-F1 0.60 single and 0.61 hierarchical (a gain within noise), against 0.08 for the majority baseline. It does not measure comprehension.
- **Personalisation** is candidate only, with no holdout result.

## What changed recently

- 2026-12-22 The packet never asked about the mechanism, and it printed a mechanism field that the plain system never fills, a main-reading mark, error codes and item names that said which text was the neutral one. All of them are gone, the items and labels are shuffled afresh, and both files were rebuilt from the saved report with no model call.
- 2026-12-21 Documentation checked against the code and the live run's report. The README, model card and limitations no longer say real inference has not run. This file takes the steward's shape, and older entries moved to [docs/history/LOG.md](docs/history/LOG.md).
- 2026-12-19 The `Live run` workflow refuses a second start while the report is on main, so a stray click cannot spend the calls twice. If GitHub will not let it open a pull request, it names the pushed branch instead of failing quietly (pull request 14, merged).
- 2026-11-29 The live run's report, packet and key reached main (pull request 7, opened by hand because GitHub Actions may not open pull requests here).
- 2026-11-29 A stray key a provider adds is dropped and named in `limitations`; it used to fail the whole read. `ControlCenterProvider` gained the caller door, `/api/humour/<caller>`.

## What is next and what is waiting on Krish

- Next (2026-12-22): Krish, or a judge they name, fills in `evals/reports/live-run-2026-11-29-judging.md` without opening the key, then a session runs `humour evaluate score-judging`. Proof: the command prints a value and an interval in place of "no reading".
- North Star check (2026-12-22): recalibration proposed. The metric names the sealed family-grouped set, but the live run read 55 other items; Krish says whether those count as the set, or a sealed set is registered and run.
- Waiting on Krish, as soon as the rebuilt packet is on main: judge it blind, and open the key only afterwards. This gives the first reading. The [evaluation protocol](docs/evaluation_protocol.md) also asks for a judge who did not build the engine.
- Open, a content-engine session: move the pin in `requirements-humour-engine.txt` past `3ef39c8`. It still points at 17 November, before the engine dropped stray keys itself. Clears when that change merges, and content-engine can then remove its own copy of the fix.
- Open, any session: install the docs steward's nightly job (issue 15) by copying ai-harness `docs/steward/caller-workflow.yml` to `.github/workflows/docs-steward.yml`. The one secret it reads was already set here on 29 November, when the live run used it. Clears when the first nightly run passes. Until then, a session that changes this repository keeps these documents current.
- Open, any session: content-engine's `NOW.md` reported in December that this engine refuses most of its reads, and on 21 December named Control Center's daily cap as what holds its shorts. Which is true is unverified here. Clears when a session counts content-engine's refusals by error code and fixes the most common one.
- Hold: do not start the `Live run` workflow again. A new run needs Krish's approval, a new plan and a new file name.

## Read next

- [docs/NORTH_STAR.md](docs/NORTH_STAR.md): the number and what it needs first.
- [README.md](README.md): the definition, how to integrate, what is measured.
- [docs/operator_runbook.md](docs/operator_runbook.md): how to run it, and every environment variable.
- [docs/evaluation_protocol.md](docs/evaluation_protocol.md): how comprehension is judged.
- [docs/limitations.md](docs/limitations.md): what not to claim.

## Do not trust

- [The first closeout note](docs/history/2026-11-17-engine-vertical-slice.md) on the live run, the API key and the North Star: true on 17 November, all changed since.
- `docs/NORTH_STAR.md` where it lists the live run as still to come: it finished on 29 November. Only Krish changes that file.
