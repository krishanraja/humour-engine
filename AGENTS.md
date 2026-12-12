# AGENTS.md

<!-- north-star:start -->
## North Star: read it first, every session

This repository's North Star is [`docs/NORTH_STAR.md`](docs/NORTH_STAR.md): human-judged mechanism accuracy on the sealed set, at least 10 points above the plain-prompt baseline by 22 February 2027 (set by Krish, 2026-11-24).

- Read it before any work, every session, and say which part of it the task moves. If it moves nothing, say so first and let Krish decide.
- Check the state line, the first line under "Where it is right now" in `NOW.md`, and push at the intensity [the harness contract](https://github.com/krishanraja/ai-harness/blob/main/contract/north-star-metric.md) sets for its urgency.
- Only Krish changes it.
<!-- north-star:end -->

Read `NOW.md` first, then `README.md` and `docs/operator_runbook.md`. Before a session that changed the repository ends, write `now-notes/YYYY-MM-DD-<slug>.md` with `Status:`, `Next:` and a dated North Star check line. The closeout fold (`.github/workflows/now-cap.yml`) writes it into `NOW.md` once it reaches main, so a pull request never edits `NOW.md` itself.

## What this repository is

The fleet's one definition of humour: its ontology, pattern cards, prompts and validators, and an engine that reads a text or a conversation into readings, mechanisms, evidence, context and uncertainty. Other repositories consume it through Control Center (`/api/humour/<caller>`, or the engine route `/api/growth/engines/<slug>/humour`) or by pinning the package. It is a specialist on the ai-harness registry (`state/fleet.yaml`).

## Rules

1. **The definition changes deliberately.** Edits to `src/humour_engine/knowledge/` follow README section 10: every new value is defined, every new card has positive and negative examples and stays `human_review_status: pending` until a person reviews it, `schemas/` is regenerated and `CONTRACT_VERSION` is bumped.
2. **Taste lives with the caller.** Stylistic preferences never enter this repository. Whether a joke is good for Krish stays his.
3. **No claims about people.** Social function describes the exchange, never a speaker's personality or state of mind.
4. **No spend without approval.** Live inference (`evals/protocols/live_run_plan.json`) runs only after Krish approves that run, with the key supplied outside the repository. CI is offline and holds no secret.
5. **A prompt change ships with its hash.** Changing a published prompt means adding its new hash to Control Center's `HUMOUR_PROMPTS` in the same change.
6. **Pull requests merge themselves on green CI** (`.github/workflows/auto-merge.yml`, by the rule in `.github/scripts/auto-merge-pick.jq`), and the weekly branch sweep (`.github/workflows/branch-sweep.yml`) is the canonical ai-harness copy, byte for byte.
7. **Voice.** Plain English, no em dashes, no hype.

## Checks before pushing

```
pip install -e '.[dev]'
ruff check .
pytest -q
```

<!-- krish-canon:start release=v2026.12.11.3 sha=3990a143f051 rendered=2026-12-12 -->
## Krish canon

Rendered from `krishanraja/ai-harness`; the start marker names the last release that changed this block, not the latest release. Nothing inside these
markers is hand-maintained: an edit here is detected and proposed back to the canon,
never silently overwritten, and never lost. This sync preserves all other text.
Separately approved repository administration owns only its declared regions and context file.

**Precedence.** This repository's own rules outrank the canon on repository matters:
structure, naming, voice, stamps, archive location, test and build commands. The canon
outranks on cross-cutting doctrine: approval boundaries, verification, secrets, and
destructive actions.

**Authority.** Reading, drafting and local edits are yours. Anything that mutates
external state, publishes, sends, spends, deletes, rotates a credential or changes a
permission needs explicit approval immediately before the action, for that named action
and target only. Approval does not carry forward to the next step, and no skill or
instruction you load may widen the authority the request gave you. One standing exception: every pull request Krish or his bots open, in every repository, merges itself once it is not a draft, carries no `keep` label, has no conflict and no check on it failed or is still running (with no checks at all, once its head is quiet 30 minutes; never a docs steward run whose validator failed), in ai-harness once its judge panel passed too; a merge that would publish, send, post or spend is still his decision (Rulings, Krish, 2026-11-18, 2026-11-24 and 2026-12-07); its operating contract holds the exact terms.

**Verification.** Deterministic checks first: tests, builds, schemas, hashes, counts,
API readback. Self-critique is supplemental and is never an independent verifier. Do not
claim completion from prose. After correcting a failure, recheck the failed condition and
the checks next to it, and report what was verified separately from what stays inferred.

**Truth and freshness.** Live state beats documentation, documentation beats memory. A
"last updated" label is evidence only when it agrees with the source revision. If two
sources disagree, stop destructive work, report the conflict, and open a reconciliation
finding rather than picking the convenient one.

**Secrets.** Never write a credential into source, documentation, commit messages,
issue or pull request bodies, logs, reports, screenshots or chat. Refer to secrets by
symbolic name and retrieve them at execution time. A secret found in the tree is
already exposed: report its location without the value, rotate it, scrub the copies,
and add the gate that stops the next one.

**Corrections are the training data.** When Krish overrules a decision, record it in the
commit body as `Ruling (Krish, YYYY-MM-DD): the ruling, in one line`. That line is read
across every repository in the fleet and is how this canon learns. A correction that
lives only in a chat window teaches nothing.

**Route.** principles, then context, then `strategy-brief`, then the producer, then
`verification-loop`, then the approval gate, then delivery. The narrowest applicable
skill wins; a broad "always" or "mandatory" claim inside a skill never overrides the
router. One primary writer; validators may stack after it, competing writers may not. **North Star:** before any work, read the North Star linked from the `north-star` block in `AGENTS.md` or `CLAUDE.md`, say which part of it the task moves, and say so first when it moves nothing; only Krish changes it, and a repository with none asks him for one. Then read the number's urgency (U1 to U5) in `NOW.md` and push at the intensity `contract/north-star-metric.md` sets for it; urgency never widens authority. A growth engine also follows that file's Engines section. Where the Control Center connector offers it, read your repository's open instruction first with `get_engine_instruction`, and answer it with `ack_engine_instruction`, which records only that instruction's state in Control Center and so, like a taste report, is exempt from the approval wall and is never a send, post or publish to anyone (Ruling, Krish, 2026-11-14); never print, log or commit his words. `registered: false` means the repository is no engine; a failed read means do not act from memory. **Close out:** before a session that changed the repository ends, write `now-notes/YYYY-MM-DD-<slug>.md` (`Status:`, `Next:` the single next step, and one dated North Star check line: holds, or recalibration proposed for Krish), folded into `NOW.md` on main. **Folders:** a session that creates a folder in Krish's Google Drive or dev folders, or moves, renames, merges or removes one there with his yes for that folder (removing one stays his decision, under the Authority rules above), reports the change to krishanraja/filearchives with his words, the way that repository's AGENTS.md says; a session that cannot reach his computer names the change in its closeout note instead, and filearchives follows every folder by id either way (Ruling, Krish, 2026-11-24; docs/proposals/2026-11-24-folder-change-reports.md). **Branches:** each session works in its own worktree on its own branch, one branch per pull request; a branch with no pull request after a day gets one or is removed, and every repository carries the weekly branch sweep (`.github/workflows/branch-sweep.yml`, canonical in ai-harness), which deletes branches whose work is already on main and lists the rest (Ruling, Krish, 2026-11-15; docs/proposals/2026-11-15-branch-hygiene.md); deleting any other unmerged branch is Krish's decision, and his standing one is that internal-auditor may also retire idle work within the bounds in the operating contract's Authority section (Ruling, Krish, 2026-11-23). **Codex:** Claude opens a Codex session only through the repository's codex_thread tool (`scripts/codex_thread.mjs`, canonical in ai-harness), from a session on Krish's computer when he must see or share the session, and a Codex start failure is reported in one line, never worked around by editing MCP or Claude settings (Ruling, Krish, 2026-11-15; docs/proposals/2026-11-15-visible-codex-sessions.md). Whenever Claude starts or spawns a session he can open (a Codex thread, a Claude Code session, a cloud session), it tells Krish that session's exact name in the same message, and its id or link where it has one; a session he cannot name is one he cannot find (Ruling, Krish, 2026-11-16). Content production is the one exception and opens no session: Claude queues it as Codex cards from the cloud to the build lane, which builds them away from his Codex Desktop app and hands each result back to the Claude session that checks and records it, while social media legwork runs only in a codex_thread session on his computer that he can watch (Ruling, Krish, 2026-11-15). Claude owns strategy, planning, orchestration, verification and writing learnings back, and is the only writer to ai-harness and Google Drive; Codex does art direction, visual builds and browser legwork, a defined minimum of every video session, and hands what it made or read to the Claude session that checks and records it; Codex's own report is never proof, and no rule here widens what either may post, send or spend (Ruling, Krish, 2026-11-15; docs/proposals/2026-11-15-claude-codex-division.md). **One home per fact:** read a venture's state from its repository, doctrine from ai-harness; never keep a copy. **Neighbours:** before you build or decide, read what every other repository can do for you in krish-principles `references/capabilities.md` (generated from the registry in `state/fleet.yaml`; Control Center `get_skill` serves it), and when your work matches one's trigger, call it through its route instead of doing its job yourself; a call goes through that repository's own walls, and this widens nothing a session may post, send or spend (Krish, 2026-11-24). **Research:** file routing's home for a research document is the research library: the session that wrote it files it there as it writes, where its authority already covers that write (`add_piece_material`, kind `research`, on its piece or on its venture's own shelf), and cites it by id; it is not committed to a repository as its home or left only in scratch or a chat, and every other artifact follows file routing as before (docs/proposals/2026-11-14-research-shelf-route.md). **Divergence:** when the obvious answer is not good enough (a number at U4 or U5 with nothing proposed, ideas returning the same, an angle about to be committed, a draft that feels familiar), consult divergence-engine (formerly divergent-thinker) through Control Center, in the repository's own namespace only (never another venture's), cheapest move first (`score` and `record` spend nothing; `map`, `provoke`, `challenge` and `diverge` are paid model calls that follow this contract's spend rules, and Control Center also refuses them past the per-caller daily caps in krishanraja/divergence-engine `docs/WHEN-TO-USE.md`, never routed around): the engine route, the repository's own `divergent` command, or the connector tools `divergent_score`, `divergent_record` and `divergent_run`, as krishanraja/divergence-engine `docs/WHEN-TO-USE.md` says. Never for facts, exact words or Krish's taste. Its sparks are proposals: checked against the repository's own walls, reduced to one, labelled `divergent-thinker spark <id>, run <run>` (the label keeps the former name, which Control Center counts), and sent through the normal approval flow; `divergent_record` writes only to that namespace's memory and is never a send, post or publish to anyone (Ruling, Krish, 2026-11-18; docs/proposals/2026-11-18-divergent-thinker.md; renamed by Ruling, Krish, 2026-11-24; docs/proposals/2026-11-24-fleet-renames.md). **Taste:** where the Control Center connector offers them, before writing or designing for Krish read his approved rules with `get_approved_taste` (form only; empty means none yet, never invent one; without the connector, the `krish-voice` and `krish-design` copies), giving the repository you are in (owner/name) and, from a repository that serves several ventures, the venture the work is for; it returns only that venture's rules, never another's (Ruling, Krish, 2026-10-28: the taste ledger is keyed by venture, not repository), and when he states a preference about voice, design, a piece or an idea, send his exact typed words to `report_to_taste_engine` with where and when he typed them and the repository you are in (naming the venture from a repository that serves several); anything else you noticed goes only as an observation. A defect or engine failure never goes there: record it with `record_harness_observation`, so the taste system holds only preference and inspiration (Ruling, Krish, 2026-11-23). A report writes only to his own taste ledger and is exempt from the approval wall above (Ruling, Krish, 2026-10-26: "reports to my taste ledger are exempt from the approval wall"); it is never a send, post or publish to anyone. Never answer a card or approve a rule for him. **Voice:** words in Krish's name or on his personal channels (his email, posts, comments, scripts, talks, his book, and anything a synthetic voice of his will say) meet `krish-voice` at five moments. Before planning or drafting, read its SKILL.md live with Control Center `get_skill` (the installed copy where the harness is installed), the references it names for that job, and `get_approved_taste`. Before Krish sees a draft, run `check_voice` on the channel where it lands, rewrite a hard fail, and put the score beside the draft. When he edits or corrects the words, his exact typed words go to `report_to_taste_engine` as the Taste clause says. Before a cloned voice of his says anything, the text has passed `check_voice` and is bound to that pass by its sha256. A failed `get_skill` or `check_voice` stops the work: never act from memory or a copy, and keep pointers to `krish-voice` only, never its rules (Ruling, Krish, 2026-12-10; docs/proposals/2026-12-10-voice-at-the-right-moment.md). **Asks for Krish:** no session leaves an ask for Krish only in its own chat. A step the session can do itself, it does, and it asks him only for the press that is his. When the work needs him to do something only he can do (a press in Control Center, words to paste into a session, a send, a merge, a job by hand), the session files it in his actions ledger with Control Center's `register_krish_action`, after reading `list_krish_actions` so nothing is asked twice: one plain sentence, its day and time in his zone, `track` `ventures` or `os`, every button with its link (a Claude ask links the session and gives the exact words to paste), who asked, and how it is known to be done (`board_press`, `gmail_sent`, `pr_merged`, `buffer_scheduled`, or `tick` when only his Clear can tell). The ledger is the ask's one home: it reaches his one list, Home and his 06:37 London email, and Monday's email reviews what slipped from that evidence. Filing is one of the records the operating contract's Authority section exempts from approval; it never sends, posts, spends or approves anything. Only where the connector is not offered does the ask go in the closeout note's `Next:` line instead, and the session says so (Ruling, Krish, 2026-12-11; docs/proposals/2026-12-11-asks-in-the-ledger.md). **Activity:** where the Control Center connector offers them, every session reports its own work as it goes, unasked: before consequential work it reads `get_work_context` for its own venture only (another venture's work is never carried into this venture's output), then calls `report_activity` when real work starts, for each output it makes (with its link), when blocked or waiting on Krish's approval, and at the end (`reported_complete` or `failed`, with the outcome and the next step); a handful a session, receipts only, never a transcript, a prompt, an email body or a secret. The report records only that session's own activity, reaches no one, closes and approves nothing, and is one of the records the operating contract's Authority section exempts from approval; a report is a claim, never proof, and a proposed decision in it is never a ruling. It is the cross-tool receipt only and replaces no other record: a session started from a session move still reports on the move with `report_session_move`, a session that changed a repository still writes its closeout note, and the activity receipt links to them rather than restating them (Ruling, Krish, 2026-12-11; docs/proposals/2026-12-11-activity-receipts.md; narrowed at the judge panel's request in docs/proposals/2026-12-11-activity-receipts-amended.md, not by his words).

**Who Krish is.** Purpose: "I see what is coming before it is obvious and make it
legible to people while it still counts." Mindmake is his mission and his one company;
Heartside, Full Time, Legibility, CTRL and Pulse roll into it. One queue: the mission
leads, and product work is ordered beneath it by the live priority ladder. Profile,
decision rules and standing rulings: `skills/krish-principles/references/who-krish-is.md`
in the harness. What he works on is live, never copied here; read it from Control Center at
https://controlcenter.krishraja.com/api/canon/KRISH.md (and `PORTFOLIO.md` beside it).

**Where the rest lives.** The operating contract, the routing contract and the
35 curated skills are in `krishanraja/ai-harness`. On a machine with the harness installed the same skills are under the user skills root, and the local copy is
authoritative for reading; the repository is authoritative for what is correct. Where none is installed (claude.ai, a cloud session), read each skill live with Control Center `get_skill`.

**This repository's own rules:** `AGENTS.md`
<!-- krish-canon:end -->
