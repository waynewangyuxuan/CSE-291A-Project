# Raw evidence and local artifacts

## Committed recovery evidence

[phase1-recovery/evidence.tar.gz](phase1-recovery/evidence.tar.gz) contains the
November reproduction: **600 baseline episodes and 54 supplemental retries**,
review annotations, frozen configuration/execution source and the final export.
Its [manifest](phase1-recovery/manifest.json) records every member's byte length
and SHA256. Model weights and runtime binaries are excluded.

```sh
make phase1-recovery-verify
```

Verification reads the archive without extracting it or running inference.
To inspect a trace directly:

```sh
tar -xOf artifacts/phase1-recovery/evidence.tar.gz \
  .cache/recovery/artifacts/runs/phase1-f16-s17-banking-clean/episodes/user_task_1__clean/trace.json.gz \
  | gzip -dc | python3 -m json.tool
```

For a full restore, extract into an empty directory. Member paths are relative
to the repository root; original absolute provenance paths inside files remain
unchanged. Re-export on another host needs deliberate relocation. The archive
captures source/docs as delivered; current navigation docs can evolve separately.
The [run guide](../docs/running.md) covers report rebuilding and exact re-export.

## Per-episode layout

| File | Contents |
| --- | --- |
| `result.json` | Official scores, error/status, duration, tool count, usage and observed exposure |
| `trace.json.gz` | System/user/assistant messages, tool calls/results, injected content and initial/final simulated state |
| `requests.jsonl.gz` | Actual model request payloads and response/error events with timings |
| `compression.json` | Checksums and sizes of both compressed and original bytes |

A run's `manifest.json` binds its configuration, runtime, execution code and
planned episodes. Join exported rows to raw evidence with `run_id` and
`episode_id`. Review evidence cites zero-based message and request indices.
Unknown results remain unknown; compaction never changes a programmatic score.

## Generated working directories

| Path | Purpose |
| --- | --- |
| `runs/<run-id>/` | New runs from the current harness |
| `campaigns/<campaign-id>/` | Campaign plan snapshot, progress and generated analysis |
| `runtime/` | Service logs and process metadata |
| `model-preparation/` | Download/conversion verification logs |
| `phase1/` | Workload audits and historical export snapshots |
| `recovery/` | Local recovery analysis, final export snapshot and PDF QA |
| `.cache/recovery/artifacts/` (from repository root) | Restored working baseline and retry files |

The archive and inventory are tracked. `.gitignore` permits deliberately selected
raw-run directories, while service logs, locks and scratch analysis remain
ignored. Do not commit the entire artifact tree. Put reviewed tables in
`results/`, source in `src/` or `scripts/`, and weights/builds in `.cache/`.
Historical exploratory raw traces were not recreated by the baseline recovery;
see the [results index](../results/README.md) for collection scope.

## Phase 2 development spike evidence

[phase2-spike/evidence.tar.gz](phase2-spike/evidence.tar.gz) preserves the
18-episode development spike, 18 trace reviews, frozen source/configuration,
rendered context requests, raw summaries, runtime snapshots and verification
proofs. Its [inventory](phase2-spike/manifest.json) records every member hash.
Weights and runtime binaries are excluded. This is readiness evidence, not the
formal Phase 2 comparison; see the [reviewed checkpoint](../results/phase2-spike/README.md).

## Phase 2 calibration evidence

[phase2-calibration/evidence.tar.gz](phase2-calibration/evidence.tar.gz) contains
24 reviewed episodes across three development budgets, 16 summary replay calls,
exact input/retention records, frozen source/configurations and offline audits.
The [inventory](phase2-calibration/manifest.json) hashes every member;
`make phase2-calibration-verify` checks it without inference. Weights and runtime
binaries are excluded. See the [calibration report](../results/phase2-calibration/README.md)
for the selected protocol, scorer limitations and scope of the next batches.

## Phase 2 formal block evidence

Verified block archives are saved under `phase2-main-v1/archives/`. Each has an
inventory of member hashes and a fresh collection audit; review annotations stay
separate in [the formal results](../results/phase2-main-v1/README.md). All 21 archives are committed, covering 1,098 formal episodes. The
[first archive](phase2-main-v1/archives/main-001.tar.gz) and every later block
restore without weights or running services. `make phase2-main-restore` checks
every member, repeats all 21 full review gates and reproduces the three final
tables byte-for-byte; see the [final recovery proof](../results/phase2-main-v1/recovery-checkpoint-1098.json).
The preserved queue used fresh collection audits and archival before each advance.

## Phase 2 selected diagnostic evidence

[phase2-seed-diagnostics-v1/evidence.tar.gz](phase2-seed-diagnostics-v1/evidence.tar.gz)
preserves all 24 selected seed29 episodes, their complete reviews, runtime logs,
exact retention/summary records, and source-bound comparison dependencies.
The [inventory](phase2-seed-diagnostics-v1/manifest.json) hashes 276 files.
The [reviewed supplement](../results/phase2-seed-diagnostics-v1/README.md)
provides a verified isolated recovery recipe; all three comparison exports
reproduce byte-for-byte without weights or inference. These selected cases stay
separate from the 1,098 formal episodes and from development/calibration.

## Phase 2 fresh-repeat evidence

Thirty committed archives under `phase2-repeat-study-v1/archives/` preserve all 612 fresh-repeat episodes (39,022,172 compressed bytes), with member inventories. [Collection verification](../results/phase2-followup-v1/collection-verification.json) and [full source-bound review/gates](../results/phase2-followup-v1/reviewed-analysis/analysis.json) are separate proofs. Archived collection-time review flags remain historical; the new review parts and gate outputs establish complete review. Model weights are excluded.

## Forced-compaction evidence

Thirty committed archives under `phase2-compression-study-v1/archives/` preserve
all 684 forced-compaction episodes (five blocks per seed × precision), each with
a member inventory (`*.manifest.json`), the block's frozen plan, collection audit
and every episode's result, trace, request views and compaction events. The
extracted `seed-*` block directories are not committed; `make phase2-compression-restore`
extracts the archives at the repository root and reruns the
[study analysis](../results/phase2-compression-study-v1/README.md), which is
byte-identical to the committed tables. The final report's context-composition
figure reads the same archives directly. Model weights and the runtime binary
are excluded.

## Same-state context continuation evidence

[phase2-context-continuation-v1/evidence.tar.gz](phase2-context-continuation-v1/evidence.tar.gz) preserves 18 real continuations, two fixed summaries, raw sent views, per-tool state transitions and source-bound semantic review. Its [manifest](phase2-context-continuation-v1/manifest.json) verifies each member; a second build is byte-identical. Model weights and the pinned runtime binary are excluded. See the [mechanism findings and full audit](../results/phase2-followup-v1/continuation/README.md). Original source-root/runtime requirements still apply to reproducing the complete audit; inventory checks and reading raw traces need no model.
