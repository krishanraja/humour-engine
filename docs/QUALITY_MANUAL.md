# Quality manual

**What this repository makes.** Readings of a line: whether it can be taken as a joke, what makes it one, which words carry it, and what a stranger would need to be told. Content and growth engines ask for one before a funny line goes out.

**What 11 out of 10 means.** A person who did not build the engine marks the 152 blinded readings of 29 November, and the share of the 55 texts the engine explains correctly is at least 10 points higher than a plain prompt's, with the 95% interval above zero. The same person marks real callers' lines as "needs explaining" or "works alone", and the engine agrees on at least 9 in 10 of each kind. The first bar is Krish's ([North Star](NORTH_STAR.md)). The second is a proposal.

**Where it stands, 24 December 2026.** Unproven. No reading has been marked by a person. The one signal the run gives without a judge goes against the engine: of 20 tweets their authors meant as sarcasm, it reads 13 as humorous under today's rules (10 on the day) and the plain prompt reads 16. That counts verdicts and says nothing about whether the explanation was right.

## How to use this

1. Pick one part and read its entry, then the file it names. [Architecture](architecture.md) shows where the part sits.
2. Follow [The loop](#the-loop). Change one thing.
3. Prove it with the named check. Where the check misses the bar, use the named judge.
4. Write the reading back into **Last result** with its date. If something got through, add a row to the misses table.

This repository is public. A caller's unpublished line, or what a named person thought of one, never goes in it.

## The parts

### The reading

- **Bar.** A person agrees with the reason it gives, in "Right mechanism: yes" on the [judging packet](../evals/reports/live-run-2026-11-29-judging.md). "Partly" is not right. A text with no joke in it is read as having none.
- **Good.** "The committee has appointed a committee to reduce the number of committees." The engine's reason: the remedy is an instance of the problem. It is in the saved report, and it is what the pattern card asks for. No person has marked it.
- **Bad.** 29 November: "My brother referred to Van Gogh as the Donny with one ear", a plain rewrite of a sarcastic tweet, came back as humour with the brother as its butt.
- **Check.** None yet: nothing that can stop a merge knows whether a reading is right. It should be the marked packet, frozen with its answers, so that a change to the prompt can be compared with it. `humour evaluate diagnostics --fixture` prints 15 of 15, and the builder wrote both the questions and the answers ([limitations](limitations.md)).
- **Judge.** Krish, or a person he names who did not build the engine. They open neither the key nor the saved report first.
- **Last result.** Never measured. Of 20 plain rewrites, each system read 11 as not humorous on 29 November.
- **Raise it.** Get the packet marked before changing a word of the prompt. Then read the engine's wrong answers together and change the one instruction most of them share. If the engine does not beat the plain prompt, [the protocol](evaluation_protocol.md) says to keep the plain one.
- **Stop when.** The number is 10 points with its interval above zero on the sealed set.

### "Needs explaining"

- **Bar.** `missing_context` is empty when the described audience can follow the line alone, and names what they lack when they cannot. content-engine, growth-full-time, growth-heartside and growth-makeyourmindup install this package at a fixed commit, and each treats anything in the field as a line that needs explaining (their code, 24 December).
- **Good.** 23 December, ten lines through Control Center: two lines that had been wrongly flagged passed, and an insider reference was still flagged ([NOW.md](../NOW.md)).
- **Bad.** The committee line above came back with "Speaker, setting and audience" missing. All 38 line readings for three of content-engine's boards were flagged the same way, so no line could pass (099ac5b).
- **Check.** Blocks the merge: `pytest -q` runs `tests/unit/test_supplied_facts.py`, which holds the instruction, and `tests/unit/test_saved_replies.py`, which holds that a run's own signals name a field that gives one answer. Neither knows what today's model does with the instruction.
- **Judge.** A stranger to the line who fits the audience. The builder chose the ten lines of 23 December and what each should get.
- **Last result.** 29 November: filled on 145 of 152 readings, 47 of the engine's 50. 23 December: 5 of 7 lines meant to need explaining were flagged, and 3 of 3 meant to work passed. Since then content-engine's 28 December board holds 41 passes out of 41, 20 of them plain facts. It may now give the other single answer.
- **Raise it.** Take 20 lines a caller has really asked about, half of them ones a stranger could not follow, have a person mark them, and read each once. That is 20 paid calls. Change the words of `MISSING_CONTEXT` in `src/humour_engine/analysis/prompt.py` only if one side is wrong more than once.
- **Stop when.** Both kinds are right 9 times in 10.

### The reply contract

- **Bar.** No reading is lost for a slip of form, and no reading with an invented quote, an unsupplied fact or a claim to have heard the speaker gets through.
- **Good.** `provided_facts[0]` is read as the first supplied fact. Eight real replies went from 5 usable to 8 (f23129a).
- **Bad.** 29 November: one tweet ending in an eye-roll emoji was refused for all three systems, because the word "eye-roll" is on the list of things only a camera could see (`UNOBSERVED_MODALITY` in `src/humour_engine/analysis/validate.py`). The emoji is in the text.
- **Check.** Blocks the merge: `pytest -q` runs `tests/unit/test_saved_replies.py`, `tests/unit/test_supplied_facts.py` and `tests/unit/test_evidence_and_guards.py`. The first puts all 165 replies of the live run through the current rules and then again with an invented quote in each. The guards match common phrases and miss a paraphrase.
- **Judge.** None needed for quotes, which are compared character by character. Whether a quote supports the claim beside it is the packet's third question.
- **Last result.** 24 December: 159 of 165 replies usable, 152 on the day of the run. All 152 readings are refused once their quotes are invented.
- **Raise it.** Let the guard pass "eye-roll emoji" when the emoji is in the text: three of the six replies still refused fail on that alone, so `USABLE` in `tests/unit/test_saved_replies.py` goes from 159 to 162. The other three claim an earlier turn or an image nobody supplied. Refusing them is right.
- **Stop when.** Every refusal left is for something the reply made up.

### The judging packet and its score

- **Bar.** A judge cannot tell which system wrote a reading, and the score cannot be read until every reading is marked.
- **Good.** `humour evaluate score-judging` prints "no reading" today, because 152 readings have no answer.
- **Bad.** 22 December: the first packet never asked about the mechanism and printed a field only two of the three systems fill (80d6b7c). The second still hinted by layout (e2c1075). Both were caught before anyone had marked it.
- **Check.** Blocks the merge: `pytest -q` runs `tests/unit/test_live_run.py`. It holds the packet to the saved report, the hidden names, the arithmetic and that a marked packet is never overwritten. It cannot hide length or style.
- **Judge.** The person marking it. The key sits beside it in public, so the blinding also rests on them.
- **Last result.** 0 of 152 marked.
- **Raise it.** Nothing in the code. Open the packet and mark it: about a click for each of four questions, and the first is the only one the score needs.
- **Stop when.** It is marked. Do not rebuild it again.

### The definition

- **Bar.** Two people using the axes and cards give one line the same labels. Every value has a definition. Every card has the evidence it needs, what is not enough, and lines that do and do not fit.
- **Good.** The card `callback_reapplication` in `src/humour_engine/knowledge/patterns/cards.yaml`: without the earlier turn it is not a callback.
- **Bad.** None recorded. All 10 cards still say `human_review_status: pending`, since 17 November.
- **Check.** Blocks the merge: `pytest -q` runs `tests/integration/test_concept_api.py` and `tests/unit/test_corpus_and_registry.py`. They hold the published copy in `schemas` to the source and keep the analysed line out of its own examples. They do not say whether a definition is a good one.
- **Judge.** A person who reviews a card and changes its status. The annotation guide in `evals/protocols/annotation_guide.md` says how two people compare labels.
- **Last result.** Never measured.
- **Raise it.** Have one person label the ten cards' own examples with the card names hidden, and compare. Rewrite the card they miss most often.
- **Stop when.** All 10 cards are reviewed. New values wait for a caller who needs one.

### What the model is told

- **Bar.** The prompts Control Center accepts are the ones published here, and a result says which wording made it.
- **Good.** The schema lists every label the validator accepts, so a reply is not refused for a word nobody gave it (f23129a).
- **Bad.** 22 and 23 December: the tool schema was rewritten twice, and results from before and after carry the same prompt and engine versions.
- **Check.** Blocks the merge: `pytest -q` runs `tests/unit/test_engine_version.py` and `tests/unit/test_controlcenter_provider.py`. New words in a prompt, a tool schema, the ontology or a pattern card need a new engine version, and a new system prompt needs its hash in `schemas/prompt_hashes.json`. Neither test says the new words are better.
- **Judge.** The marked packet, once there is one.
- **Last result.** Engine 0.2.0, 24 December. System prompts unchanged since 17 November.
- **Raise it.** After the packet is marked, run a new wording on the same 55 texts. That is up to 110 model calls for one system and needs Krish's yes and a new plan.
- **Stop when.** A new wording does not beat the old one on the same texts. Put the old one back.

### The ways in

- **Bar.** Python, the command line, HTTP and MCP give the same answer to the same request, and a call that failed never carries a verdict.
- **Good.** Every caller goes through Control Center and holds no model key. Four install the package at a fixed commit. internal-auditor installs the latest main for each weekly run. growth-mindmake and growth-legibility install nothing: they send the plain prompt with a copy of the reply format, so the validator here never sees their answers.
- **Bad.** 24 December: growth-full-time, growth-heartside and growth-makeyourmindup still install f23129a, from before "needs explaining" was repaired. The copy in growth-mindmake and growth-legibility is older still, but neither reads that field.
- **Check.** Blocks the merge: `pytest -q` runs `tests/integration/test_interfaces.py`, `tests/unit/test_contracts.py` and `tests/unit/test_packaging.py`. Nothing here can see which version a caller installs.
- **Judge.** The caller, whose own checks treat "unavailable" as no pass.
- **Last result.** 24 December: all pass. What callers asked and got: read live, Control Center's usage meter.
- **Raise it.** Move those three growth engines to the current commit, each by a pull request in its own repository.
- **Stop when.** Every caller that installs the package is on a commit from 23 December or later.

### Comparing versions, and taste profiles

- **Bar.** Two versions of a line are read under one budget and set side by side, with no winner picked. A profile's verdict never changes the reading.
- **Good.** A single rejection never becomes a rule (`tests/unit/test_profiles_and_tasks.py`).
- **Bad.** None recorded.
- **Check.** Blocks the merge: `pytest -q` runs `tests/unit/test_profiles_and_tasks.py`. It covers invented profiles only.
- **Judge.** Krish, when he picks between his own versions.
- **Last result.** Never measured. No repository in the fleet asks for a profile fit.
- **Raise it.** Leave the code. Put two versions of one of his lines beside each other for him and see whether the difference it names is the one he used.
- **Stop when.** Now, until a caller asks for more.

## The loop

[AGENTS.md](../AGENTS.md) owns the rules. [README section 10](../README.md#10-changing-the-definition) owns a change to the definition. To raise a part:

1. Write the reply or the line that shows the fault into the part's test file. Watch it fail.
2. Change one thing. If the model will be told something different, raise the engine version and add its line in `tests/unit/test_engine_version.py`.
3. Run `ruff check .` and `pytest -q`. Both are offline and free.
4. If `tests/unit/test_saved_replies.py` goes red, a reading that got through is now lost. Say in the pull request which one and why that is right, or put it back.
5. To see what a model really does, a caller asks through Control Center: a paid call each. The `Live run` workflow stays shut until Krish approves a new plan.
6. A merge reaches internal-auditor at its next weekly run. Every other caller stays on its commit until it is moved. Move them, then write the reading back here.

## Focus on

- The packet. Building is ahead of proof: 608 unticked boxes, 4 for each of 152 readings.
- Real callers' lines. `data/fixtures/diagnostic_cases.yaml` is marked `synthetic_unreviewed`, and the one-answer fault showed only on real boards (099ac5b).
- The reply contract. It has lost good readings three times: a stray key (d883e31), the form of a citation (f23129a), a field nobody had explained (099ac5b).
- Both answers. After any change to a verdict, count how often each one is given before trusting it.

## Avoid

- Quoting 15 of 15 as quality. The builder wrote the answers ([limitations](limitations.md)).
- Calling all 38 flagged lines wrong. Some of them do need explaining, and no person has marked them.
- Anything that lets the judge see which system spoke. It took two repairs in one day (80d6b7c, e2c1075).
- Starting the `Live run` workflow again. The run of 29 November spent its 165 calls, and a second start is refused while its report is on main (f55412a).
- Putting taste in here. A line such as "we prefer" belongs to the caller ([AGENTS.md](../AGENTS.md)).
- Committing build output. A tracked `build` folder held 53 copies, 5 of them stale (ec752c3).

## Misses that became checks

| Date | What got through | The check that stops it now |
|---|---|---|
| 17 November | Review found a refused reading could leave its evidence in the result | `tests/adversarial/test_review_findings.py` |
| 29 November | One stray key failed a whole reading | `tests/unit/test_evidence_and_guards.py` |
| 19 December | Notes still told the reader to start a run that had already been spent | The `Live run` workflow refuses while its report is on main |
| 22 December | Stale build copies could be installed in place of the source | `tests/unit/test_packaging.py` |
| 22 December | A sound reading refused for how it cited a fact | `tests/unit/test_supplied_facts.py` and `tests/unit/test_saved_replies.py` |
| 22 December | The packet hinted at which system spoke | `tests/unit/test_live_run.py` |
| 23 December | "Needs explaining" on 38 lines out of 38 | `tests/unit/test_saved_replies.py`, for the next saved run. No check yet on what callers get |
| 24 November and 23 December | A session note that gave a reason after "holds." was refused only once it was on main, and the checks on main then failed | `tests/unit/test_fleet_wiring.py` |
| 24 December | Two rewrites of the tool schema under one version | `tests/unit/test_engine_version.py` |
| 24 December | A reading refused because it named an emoji | No check yet |

## Open

- **Krish:** mark the packet, or name who will. Whether these 55 texts count for the North Star, which names a sealed set, is also his to say.
- **Krish:** 20 paid calls on callers' lines, to see whether "needs explaining" now passes everything.
- **A session in growth-full-time, growth-heartside and growth-makeyourmindup:** move the pinned commit to 23 December or later.
- **A session here:** the emoji guard, described under The reply contract. It gives callers readings they are refused today.
- **Built and not reachable:** the local style classifier. Its model file is not in the repository, so the style and attribution tasks answer "unsupported" until somebody rebuilds it ([runbook](operator_runbook.md)). It scored macro-F1 0.602 on 202 sealed texts and does not measure whether a joke is understood.
