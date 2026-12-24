# Limitations

- **Comprehension is unverified.** The approved live run finished on 2026-11-29, and nobody has judged its
  outputs. Its mechanical signals (valid spans, schema failures, latency) say nothing about whether a reading is right.
- **Fixture checks are engineering checks.** The 15/15 pass rate shows that contracts, validators and
  rendering behave as designed. The fixture answers were written by the implementer, so it says nothing about understanding.
- **Human evaluation has not run.** The annotation guide, Label Studio config, pairwise packets and agreement
  statistics are built, and the live run has a blinded packet, but no
  annotations or judgements exist yet.
- **The packet's blinding is not perfect.** It hides the systems' names and the layout that gave them away. It does not
  rewrite their words, so length, style and the number of readings can still hint at a system. The key and the saved
  report, which both name the systems, sit beside the packet in this public repository, so the blinding also rests on
  the judge not opening them first.
- **Style classifier scope.** It covers one dataset's five labels, uses TF-IDF features and has a small test
  set (202 texts, 35 to 49 per class). The hierarchical variant's gain is within noise. The neutral class may
  be separated partly by register.
- **Guards are pattern-based.** The modality and psychological-claim guards use regular expressions. They catch
  common phrasings, not every paraphrase. They also refuse some sound readings: a reply that names an "eye-roll" emoji
  printed in the text is refused as a claim about something seen (3 replies of the live run). Human review of unsupported claims remains part of the protocol.
- **Lexical retrieval** has not yet been shown to beat the no-retrieval baseline. The live run holds that
  comparison (`ontology` runs without retrieval, `engine` with it), and it waits for the judging.
- **Profiles** are descriptive rule fits from explicit feedback. Predictive performance is unmeasured until enough
  timestamped feedback exists for a temporal holdout.
- **Multimodal.** Only text and transcripts read as text are processed. A transcript cannot establish vocal
  sarcasm or deadpan delivery. Image, audio and video return `unsupported`.
- **Synthetic counterfactual edits** are not enabled. Only caller-supplied variants are compared, and an
  observed change still needs human validation.
- **Languages.** The ontology, prompts and fixtures are English. Other languages are untested.
- **Style model artifact authenticity.** The pickle loads only when its sha256 matches the sidecar, but both
  live in the same directory. Anyone who can write there can replace both. Load only artifacts you built.
