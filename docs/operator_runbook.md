# Operator runbook

## Install and check

```bash
pip install -e '.[dev]'
```

```bash
humour doctor
```

```bash
python3 -m pytest -q
```

## Fetch the pinned sources (needed for corpus work only)

```bash
mkdir -p ../humour-sources && cd ../humour-sources
git clone https://github.com/MaryKenneth/XAI_humour_styles && git -C XAI_humour_styles checkout 0eaaef08be347a4fbdadc0f1fbcad8eee4e516a5
git clone https://github.com/MaryKenneth/Two_Model_Humour_Style && git -C Two_Model_Humour_Style checkout 23a0409728f1cc1616a4336306ed67275917ea3c
git clone https://github.com/iabufarha/iSarcasmEval && git -C iSarcasmEval checkout dfc708b53bde1bb571abfb5692f63231c2232195
```

Verify the hashes:

```bash
humour sources audit --root S02=../humour-sources/Two_Model_Humour_Style --root S06=../humour-sources/iSarcasmEval
```

## Rebuild the style model and report

```bash
humour evaluate style --s01 ../humour-sources/XAI_humour_styles --s02 ../humour-sources/Two_Model_Humour_Style
```

The run resumes from verified checkpoints under `artifacts/runs/<run_id>/`. Its test partition can be used
once per frozen configuration (`evals/reports/test_ledger.json`). To change the configuration, retire the test
and create a new independent one before making another confirmatory claim.

## Enable live inference

Subscription route, first for evaluation runs (Ruling, Krish, 2026-11-29: run on the subscription, not an API
key): the `claudecode` provider runs `claude -p` with the engine's published system prompt, no tools and the
tool's JSON schema, and validates the JSON reply against that schema itself. It needs `CLAUDE_CODE_OAUTH_TOKEN`
in the environment and the `claude` CLI on PATH (`npm i -g @anthropic-ai/claude-code`). Each call runs in an
empty temporary directory, so no repository's CLAUDE.md reaches the model.

The approved bounded live run (`evals/protocols/live_run_plan.json`, 55 items by plain, ontology and engine,
at most 330 calls) **finished on 2026-11-29 and must not run again**: the `Live run` workflow
(`.github/workflows/live-run.yml`) refuses to start while its report is on main. A new run needs Krish's approval, a
new plan and a new stem. The workflow is started by hand in GitHub Actions (input `cli_json_schema`, default true) and calls
`humour live-run --provider claudecode --plan evals/protocols/live_run_plan.json`, which:

- builds each request the way the plan was built and runs it through `analyse()` once per system, with one
  repair on a schema failure and the second assessment off;
- stops hard at the plan's `max_calls`, and after five Claude Code failures in a row (a usage limit or a lost
  login) rather than spend calls on certain failures;
- writes `evals/reports/live-run-2026-11-29.json` after every output (every output, raw payloads, and the
  mechanical signals: rephrases read not_supported, how often each answer was given and any field where 9 readings in 10
  gave the same one (both since 2026-12-24, so not in the saved report), valid-span rate, schema failure rate on the first call and
  after repair, p50 and p95 latency), `live-run-2026-11-29-judging.md` (system names hidden behind A, B and C,
  shuffled per item) and `live-run-2026-11-29-judging-key.json` (the key, opened only after judging; `humour evaluate
  score-judging` reads both, `docs/evaluation_protocol.md` section 3);
- uploads them as an artifact and opens a pull request with them. GitHub Actions could not open one here on
  2026-11-29; the workflow then names the pushed branch, so open the pull request by hand.

Before a newly approved run, `humour live-run --limit-items 1` (three calls) checks the route locally. Those calls are
live too, so they need the same approval, and `--stem` keeps them from overwriting the saved report.

Control Center route, with no key held here: set `HUMOUR_ENGINE_CC_CALLER=<caller>` (a repository named in Control
Center's `HUMOUR_CALLERS`) or `HUMOUR_ENGINE_CC_ENGINE=<slug>` (a registered growth engine), plus
`HUMOUR_ENGINE_CC_BEARER` from the caller's own secret store, and allow the `controlcenter` provider. README
section 4 has the details.

Direct route:

1. Put `ANTHROPIC_API_KEY` in the environment, outside the repo. Never paste it in chat or commit it.
2. Review `evals/protocols/live_run_plan.json` (`humour evaluate plan-live`) for maximum calls and tokens,
   and multiply by the current provider price.
3. Approve the spend, then run requests with `--live` or set `allowed_provider_ids: ["anthropic"]` and
   `allow_external_inference: true`.

## Environment variables

| Variable | Effect |
|---|---|
| `CLAUDE_CODE_OAUTH_TOKEN` | Krish's subscription token for the `claudecode` provider (a GitHub secret on this repository) |
| `HUMOUR_ENGINE_CLAUDE_BIN` | path to the `claude` CLI when it is not on PATH |
| `ANTHROPIC_API_KEY` | key for the direct Anthropic provider |
| `HUMOUR_ENGINE_MODEL` | model id for the direct and `claudecode` providers (default `claude-sonnet-5-5`) |
| `HUMOUR_ENGINE_CC_CALLER`, `HUMOUR_ENGINE_CC_ENGINE`, `HUMOUR_ENGINE_CC_BEARER`, `HUMOUR_ENGINE_CC_URL` | the Control Center provider's door, bearer and base address |
| `HUMOUR_ENGINE_FIXTURE` | `1` turns on the fixture provider |
| `HUMOUR_ENGINE_STYLE_MODEL` | path to the style model (default `artifacts/style_model.pkl`) |
| `HUMOUR_ENGINE_PROFILE_DIR` | where taste profiles are stored (default `data/profiles`, gitignored) |
| `HUMOUR_ENGINE_OWNER_SCOPE` | the one profile scope a server serves |
| `HUMOUR_ENGINE_SECOND_ASSESSMENT` | `auto` turns on the bounded second assessment (default `off`) |

## Serve

`humour serve` binds to 127.0.0.1 and refuses public addresses because it has no authentication.
`humour mcp` speaks MCP over stdio. Raw inputs are not logged, and uvicorn access logs are off.

## Removals

Add `{source_id, row_ref, reason, date}` to `excluded_records` in `sources/registry.yaml`, then rebuild.
Every importer filters these records. Deleting existing artifacts is a separate action that needs explicit approval.
