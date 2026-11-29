Status: The approved bounded live run (55 items by plain, ontology and engine, at most 330 calls) has a subscription route: the `claudecode` provider runs `claude -p` on CLAUDE_CODE_OAUTH_TOKEN, `humour live-run` executes the plan with a hard stop at max_calls, and the hand-started `Live run` workflow ships the report, the blinded judging packet and its key as a pull request. Nothing has run yet; no published prompt changed.
Next: Start the `Live run` workflow in GitHub Actions, then judge `evals/reports/live-run-2026-11-29-judging.md` blind.
Changed: src/humour_engine/models/providers.py (ClaudeCodeProvider), src/humour_engine/evaluation/live_run.py, `humour live-run`, .github/workflows/live-run.yml, docs/operator_runbook.md, README.md.
North Star check (2026-11-29): holds.
