---
repo: krishanraja/humour-engine
product: humour-engine (the fleet's one definition of humour)
as_of: 2026-12-28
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

## Where it is right now (as of 2026-12-28)

<!-- north-star-state {"week_of":null,"week_target":null,"current":null,"current_as_of":null,"current_source":"evals/ human evaluation of the bounded live run","urgency":4,"urgency_reason":"not measured yet"} --> **North Star number: U4, far behind.** Human-judged mechanism accuracy on the sealed family-grouped set: the engine minus the plain-prompt baseline: not measured yet, on the way to 10 percentage points by 22 February 2027. Measuring it is the first job.

- The job that files session notes into this page now accepts a note with a title, and one that gives a reason after "holds." on its North Star line. Twice a note with such a reason was refused only after it had merged, and the checks on the main branch then failed, on 24 November and 23 December. The check is a byte for byte copy of `scripts/closeout/check.mjs` in ai-harness, as repaired on 28 December. Every pull request now also runs that job's real steps in a scratch copy with any waiting note, so a note it cannot file fails the tests before the merge. No prompt, card or contract changed, and the North Star number is still not measured. (2026-12-28)
- The two lines in the North Star file that say which of Krish's goals this project helps, and what the project is for, are now plain sentences that make sense to someone who has never seen it. The North Star, its number, target and date are unchanged. (2026-12-25)
- The North Star file now names the goal of Krish's that this repository serves, and says in one line what the repository is there to do. Its North Star, number, target and date are unchanged. (2026-12-25)
- `docs/QUALITY_MANUAL.md` says what good means for each part a caller can reach, what checks it and how to raise it, and every pull request checks that the paths and checks it names are real. The 165 saved replies of the live run now go through the current validator on every pull request, so a change that loses a reading fails. A new wording of a prompt, tool schema or pattern card now needs a new engine version (0.2.0). 234 tests pass and 1 is skipped. (2026-12-24) (2026-12-24)
- A caller can tell a line that works from one that needs explaining again. content-engine treats anything in `missing_context` as "needs explaining", but the tool schema described the field only as a list of strings, so replies filled it with whatever they had not been told ("speaker, setting and audience"). All 38 line readings made for three of its boards said "needs explaining", the four memes its own runs had read among them; in the 29 November live run 114 of 128 supported readings had the field filled. The schema now says the field is only for what the audience needs and has not been told, and that the rest goes in `limitations`. Nothing empties the list, and no published prompt, card, contract or caller rule changed. Tried through Control Center on ten lines on 23 December: both lines that had been wrongly flagged now pass, a third that works passes, and five of the seven meant to need explaining are still flagged (an insider reference, two bare remarks, and two lines that strangers had said they could not follow). The other two were a joke about an unnamed colleague, read as working, and a flat sum, read as ambiguous. (2026-12-23)
- A caller that supplies facts no longer loses good readings to the form of a citation. content-engine supplies one with every read, and the validator threw a whole reading away when the reply cited it as `provided_facts[0]`, named no number, or put a target or a second structure among the labels. Eight of its real replies, saved and checked offline, went from 5 usable to 8. The 165 replies of the live run would go from 152 to 159; its saved report and judging packet are untouched. A fact that was not supplied and a quote that is not in the text are still refused. The tool schema now lists the label values and says how to cite. No published prompt, card or contract changed. (2026-12-22)
- A green pull request labelled `keep` no longer merges itself here. Until today `auto-merge.yml` never read labels, so one Krish had labelled to wait would have merged as soon as its checks passed. The label counts in any letter case, and it is read again just before the merge. No prompt, card or contract changed. (2026-12-22)
- The tracked `build/` folder is gone and ignored. It held 53 copies made on 17 November, and five of them differed from `src`. Installing from a checkout could put those old copies in place of `src`, depending only on file times. Nothing in this repository read it. No prompt, card or contract changed, and the live run's packet is untouched. (2026-12-22)
- The judging packet can give the North Star number, and it waits for a person. Every one of the 152 readings asks "right mechanism: yes, partly, no", and `humour evaluate score-judging` turns the filled packet into engine minus plain with its 95% interval. No system's name or layout shows in it; length and style can still hint at one ([limitations](docs/limitations.md)). The number is not measured: nobody has judged. (2026-12-22)
- **The gap: the model has run and nobody has judged it.** The one approved live run finished on 29 November: 55 items through three systems, 165 calls of a possible 330, 13 outputs refused by the validators. Until a person marks the readings, comprehension stays unproven. (2026-12-21)
- **Working today:** text and conversation analysis with evidence spans, compare, profile fit, and counterfactuals on supplied variants, through the CLI, loopback HTTP and MCP. Other repositories import `humour_engine.concept` (contract 1.0) or call Control Center's humour route. 145 tests pass and 1 is skipped (run 2026-12-22).
- **Measured:** only the local style classifier, on 202 sealed texts: macro-F1 0.60 single and 0.61 hierarchical (a gain within noise), against 0.08 for the majority baseline. It does not measure comprehension.
- **Personalisation** is candidate only, with no holdout result.

## What changed recently

- 2026-12-28 `.claude/hooks/harness-closeout.mjs`, its fingerprint in `.github/workflows/now-cap.yml`, five test cases in `tests/unit/test_fleet_wiring.py`, and one row each in the README and the quality manual.
- 2026-12-24 the live run's signals name a field that gave one answer 9 times in 10. In the saved run `missing_context` was filled on 145 of 152 readings, 51 of the 58 read as supported; the "114 of 128" in the entry of 23 December could not be reproduced from the saved report. growth-full-time, growth-heartside and growth-makeyourmindup still install f23129a, from before that field was repaired, and flag any line with something in it. internal-auditor installs the latest main for each weekly run, so a merge here reaches it without a pin move. The validator still refuses a reading that names an eye-roll emoji printed in the text.
- 2026-12-23 `src/humour_engine/analysis/prompt.py` (`missing_context` and `limitations` descriptions), its tests, README and architecture.
- 2026-12-22 The packet no longer lists evidence quotes or gives the reasoning a line of its own, because the systems used them unequally and that hinted at which one spoke. Both stay in the saved report. The packet was rebuilt with no model call, before anyone had marked it.
- 2026-12-22 The packet never asked about the mechanism, and it printed a mechanism field that the plain system never fills, a main-reading mark, error codes and item names that said which text was the neutral one. All of them are gone, the items and labels are shuffled afresh, and both files were rebuilt from the saved report with no model call.
- 2026-12-21 Documentation checked against the code and the live run's report. The README, model card and limitations no longer say real inference has not run. This file takes the steward's shape, and older entries moved to [docs/history/LOG.md](docs/history/LOG.md).
- 2026-12-19 The `Live run` workflow refuses a second start while the report is on main, so a stray click cannot spend the calls twice. If GitHub will not let it open a pull request, it names the pushed branch instead of failing quietly (pull request 14, merged).
- 2026-11-29 The live run's report, packet and key reached main (pull request 7, opened by hand because GitHub Actions may not open pull requests here).
- 2026-11-29 A stray key a provider adds is dropped and named in `limitations`; it used to fail the whole read. `ControlCenterProvider` gained the caller door, `/api/humour/<caller>`.

## What is next and what is waiting on Krish

- Next (2026-12-28): Krish, or a judge they name who did not build the engine, fills in `evals/reports/live-run-2026-11-29-judging.md` without opening the key or the saved report, then a session runs `humour evaluate score-judging`. Proof: the command prints a value and an interval in place of "no reading".
- North Star check (2026-12-28): holds.
- Waiting on Krish: a yes to a docs steward run here every night (issue 15), because each run is a model run. No session installs it before that yes. After it, a session copies ai-harness `docs/steward/caller-workflow.yml` to `.github/workflows/docs-steward.yml`. The secret it reads was set here for the live run on 29 November; whether it is still set is unverified. Until then, a session that changes this repository keeps these documents current.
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
