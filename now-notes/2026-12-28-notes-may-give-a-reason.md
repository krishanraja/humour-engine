# A session note may have a title and give its reason

Status: The job that files session notes into this page now accepts a note with a title, and one that gives a reason after "holds." on its North Star line. Twice a note with such a reason was refused only after it had merged, and the checks on the main branch then failed, on 24 November and 23 December. The check is a byte for byte copy of `scripts/closeout/check.mjs` in ai-harness, as repaired on 28 December. Every pull request now also runs that job's real steps in a scratch copy with any waiting note, so a note it cannot file fails the tests before the merge. No prompt, card or contract changed, and the North Star number is still not measured.
Changed: `.claude/hooks/harness-closeout.mjs`, its fingerprint in `.github/workflows/now-cap.yml`, five test cases in `tests/unit/test_fleet_wiring.py`, and one row each in the README and the quality manual.
Next: Krish, or a judge they name who did not build the engine, fills in `evals/reports/live-run-2026-11-29-judging.md` without opening the key or the saved report, then a session runs `humour evaluate score-judging`. Proof: the command prints a value and an interval in place of "no reading".

North Star check (2026-12-28): holds.
