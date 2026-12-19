---
as_of: 2026-12-19
---

# NOW: humour-engine

**What it is.** The fleet's one definition of humour: ontology, pattern cards, prompts and validators, and an engine that reads text or a conversation into readings, mechanisms, evidence, context and uncertainty.

## Where it is right now

<!-- north-star-state {"week_of":"2026-11-23","week_target":null,"current":null,"current_as_of":null,"current_source":"evals/ human evaluation of the bounded live run","urgency":null,"urgency_reason":"not measured yet: the bounded live run and its human evaluation have not run"} --> **North Star number: not measured yet.** Human-judged mechanism accuracy on the sealed set, at least 10 points above the plain-prompt baseline by 22 February 2027 (set by Krish, 2026-11-24).

- The approved bounded live run did run, on 2026-11-29 (workflow run 46311367640): 165 calls against a cap of 330, no early stop, 13 outputs failed validation (plain 2, ontology 6, engine 5, all no_valid_interpretation or interpretation_rejected, none a schema failure). Its report, blinded judging packet and key reached main in pull request 7, opened by hand because GitHub Actions may not open pull requests here. Nobody has judged it yet, so the North Star number is still unmeasured. The Live run workflow now refuses to start again while that report is on main, so a stray start cannot spend the calls twice. (2026-12-19)
- The approved bounded live run (55 items by plain, ontology and engine, at most 330 calls) has a subscription route: the `claudecode` provider runs `claude -p` on CLAUDE_CODE_OAUTH_TOKEN, `humour live-run` executes the plan with a hard stop at max_calls, and the hand-started `Live run` workflow ships the report, the blinded judging packet and its key as a pull request. Nothing has run yet; no published prompt changed. (2026-11-29)
- humour-engine joined the fleet on 2026-11-24: AGENTS.md with a north-star block and the Krish canon block (ai-harness render.mjs, v2026.11.24.5), CLAUDE.md, CI (ruff and pytest, offline, no secret), auto-merge on green CI, the closeout fold and the weekly branch sweep (byte for byte from ai-harness). Krish set the North Star that day: human-judged mechanism accuracy on the sealed set, at least 10 points above the plain-prompt baseline by 22 February 2027, not measured until the bounded live run and its human evaluation run. Its closeout note never folded because its North Star check line carried words after "holds."; this note carries it instead. Since 2026-11-29 the engine drops keys a provider adds that the candidate schema does not name and names them in limitations, so one stray key no longer fails a whole read; ControlCenterProvider speaks Control Center's caller door (HUMOUR_ENGINE_CC_CALLER, /api/humour/<caller>) beside the growth-engine door; README section 5 adds the Punch-up, not verdict pattern. No published prompt changed. content-engine can now drop its local prune_to_schema and URL rewrite in scripts/post-pack/humour_check.py once it pins this commit. (2026-11-29)
- documentation checked against the code on 2026-11-29. README says where humour-engine sits in Krish's second brain (a consultant that sparks him into life), its test count is the measured 128 passing and 1 skipped, and its map names the taxonomy loader, NOW.md, now-notes and .github. The runbook points at the real test ledger (evals/reports/test_ledger.json), gives the Control Center route to live inference and lists every HUMOUR_ENGINE_ variable the code reads; the model card and architecture name the Control Center provider. Every relative link and backticked repository path in the Markdown resolves, apart from paths in other repositories and gitignored run outputs. (2026-11-29)
- Local vertical slice complete: text and conversation analysis with evidence spans, context, uncertainty;
  compare; profile fit; counterfactual on supplied variants; CLI, HTTP (loopback) and MCP.
- Style classifier measured on a sealed family-grouped test (202 texts): macro-F1 0.60 (single), 0.61
  (hierarchical, gain within noise), 0.08 majority baseline.
- Consumer surface: `humour_engine.concept` (CONTRACT_VERSION 1.0) plus `schemas/` for other repositories.
- Real inference: not run. Human evaluation: pending. Personalisation: candidate only.

## What is next and what is waiting on Krish

- Next (2026-12-19): Krish judges evals/reports/live-run-2026-11-29-judging.md blind, opening live-run-2026-11-29-judging-key.json only afterwards; do not start the Live run workflow again.
- North Star check (2026-12-19): holds.

## What changed recently

- 2026-12-19 .github/workflows/live-run.yml gains a guard against a second run of the approved plan and names the pushed branch when it cannot open the pull request.
- 2026-11-29 src/humour_engine/models/providers.py (ClaudeCodeProvider), src/humour_engine/evaluation/live_run.py, `humour live-run`, .github/workflows/live-run.yml, docs/operator_runbook.md, README.md.
- 2026-11-29 the engine prunes provider keys the candidate schema does not name and lists them in limitations; ControlCenterProvider gains the caller door. Carried from 2026-11-24: the 2026-11-17 closeout note moved to docs/history/ that day, since the fold reads only Status, Changed, Next and the North Star check line.
- 2026-11-17: [engine vertical slice](docs/history/2026-11-17-engine-vertical-slice.md)
