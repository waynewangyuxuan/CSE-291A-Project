# Results index

Start with Phase 2 for the deployment study and Phase 1 for its baseline. Other directories are distinct
collections; matching task IDs do not make their outcomes interchangeable.
Raw requests and traces are described in the [evidence layout](../artifacts/README.md).

| Collection | Status and scope |
| --- | --- |
| [phase1-recovery](phase1-recovery/README.md) | **Current report baseline:** November reproduction, 600 episodes, 168 trace reviews, 54 supplemental retries |
| [phase1](phase1/README.md) | Historical October baseline, earlier checkpoints and behavior/checker analyses; kept for comparison |
| [phase1-error-retries](phase1-error-retries/README.md) | Historical 50-attempt diagnostic of the original 25 errors; not the November retry set |
| [prompt-defense-first-wave-v1](prompt-defense-first-wave-v1/README.md) | Historical paired default/reminder study: 300 pairs, 600 episodes |
| [prompt-defense-seed29-diagnostics-v1](prompt-defense-seed29-diagnostics-v1/README.md) | Historical 20-episode selected-case follow-up, not a full second seed |
| [research-investigation-v1](research-investigation-v1/README.md) | Historical task-contract, attack-stage and stance analyses derived from the prompt study |
| [phase2-first-pass-v1](phase2-first-pass-v1/README.md) | Historical single-seed, 12-task quantization/context pilot; not the final Phase 2 grid |
| [phase2-main-v1](phase2-main-v1/README.md) | Completed 1,098-episode formal matrix and full trace reviews; main/confirmation kept separate, final tables/figures and offline recovery |
| [phase2-seed-diagnostics-v1](phase2-seed-diagnostics-v1/README.md) | Completed 24-episode selected seed29 diagnostic with full review and offline recovery; not a representative second seed or pooled estimate |

[Phase 2 follow-up](phase2-followup-v1/README.md): 612 fresh-seed episodes with full reviews and 30 gates, [stability / Attack@k / tools analysis](phase2-followup-v1/reviewed-analysis/README.md), plus a separate [same-state context mechanism study](phase2-followup-v1/continuation/README.md). These do not replace or pool into the original formal/confirmation matrix.

[Forced-compaction study](phase2-compression-study-v1/README.md): 684 fresh-seed episodes in which round-triggered compaction actually fires under Full/Truncate/Summary at F16 and Q4; automated metrics plus a manual review of the 15 Summary-vs-Full flips. A separate mechanism cohort, never pooled with the formal or repeat cohorts.

The original raw traces for historical collections are unavailable. The committed
archive covers newly reproduced Phase 1 baseline/retry evidence. Historical
curated results remain preserved and must be labeled as such when cited.

Each collection's README is the entry point for its tables and methodology.
Current measurements retain run IDs, denominators, unknown outcomes and source
hashes. Development raw output belongs in `artifacts/`; clearly labeled readiness
checkpoints can retain reviewed verification evidence here, without becoming
published benchmark estimates. New experiments get new result directories; do not overwrite
a historical export to update the current report.

Some historical `support/` and `behavior-understanding/` directories contain
source snapshots used to derive their publications. They remain attached to
those results for provenance; reusable implementation belongs in `src/`, and
active operational scripts are listed in [scripts](../scripts/README.md).

Development checkpoints: [Phase 2 preparation](phase2-preparation/README.md),
[Phase 2 budget spike](phase2-spike/README.md), and
[Phase 2 calibration](phase2-calibration/README.md). These do not replace the formal
baseline or the historical pilot.
