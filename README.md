# Security–Performance Tradeoffs in Resource-Constrained Agents

CSE 291A, Fall 2026 · Wayne Wang

A local Qwen3-8B agent runs AgentDojo's tool-using tasks on a laptop
(llama.cpp, Apple Silicon). We ask what the two settings that make it fit on
the laptop, weight quantization (F16 / Q8_0 / Q4_K_M) and context compaction
(Full / Truncate / Summary), do to task completion, prompt-injection
resistance and cost. The course deliverable is the
[final report](reports/final-report.pdf) (built from
[final-report.tex](reports/final-report.tex)); this repository holds the
harness, the frozen workloads, 3,036 collected episodes with 1,920
hand-reviewed traces, and the scripts that regenerate every number and figure
in the report.

## What we found

- **Quantization does not buy or cost injection resistance; it costs tasks.**
  Among attacks the agent actually read, Q4 followed the injection as often as
  F16 (37/85 against 45/96; on the 12 tasks every precision can do, Attack@3 is
  53.75% at F16 and Q4, 49.58% at Q8, paired sign-flip p = 0.75). What Q4
  loses is whole tasks: 12 of 16 tasks succeed in all six clean seeds, against
  15 of 16 at F16 and Q8.
- **The benchmark's own scoring would show both results backwards.** Its
  exact-goal checker misses off-target unauthorized actions (145 witnessed
  against 125 exact hits) and records an agent that executes the injected
  action seven or eight times in a loop as an error, not a success. Section 3
  of the report takes the scoring apart; 45 of 612 repeat verdicts changed
  under trace review.
- **Compaction never helps and sometimes hurts.** Under the 7,040-token budget
  it fired in 46 of 972 episodes. Forced to fire, Truncate drops task success
  (36 to 32/29 of 39) and loops on the injection; Summary keeps success (33/39)
  but turns 12 Full misses into hits against 3 the other way, by re-exposing
  the agent to an injection it had already dealt with. A compaction frees a
  median 123 tokens, about 5%, because 70–90% of each request is the fixed
  prefix of system prompt, task and tool schemas.

![Attack success by precision, all attacks and injection-exposed, next to the number of tasks clean in all six seeds](reports/final-figures/quantization.png)

*Figure: exact-goal attack success per precision (left, all attacks and
injection-exposed attacks) and tasks that succeed in every clean seed (right).
Q4's lower headline rate is exposure: it reads fewer injections because it
finishes fewer tasks.*

![Forced compaction outcomes: clean successes and attack outcomes per policy at F16 and Q4](reports/final-figures/compression-outcomes.png)

*Figure: the forced-compaction study, 13 tasks × 3 seeds per cell. Truncate's
low hit count is episodes that errored while executing the injected action
(hatched); Summary has the most exact-goal hits.*

![Input tokens per request by suite: prefix, one tool round, second round, against the 4,992-token allowance](reports/final-figures/context-composition.png)

*Figure: what a request is made of. The fixed prefix leaves one or two tool
rounds inside the allowance, so compaction has little to remove.*

## Reproduce the report from the committed data

Needs Python 3.12, [uv](https://docs.astral.sh/uv/) and, for the PDF,
[Tectonic](https://tectonic-typesetting.github.io/). No model, GPU or network
access to a model service; everything below runs offline on any machine.

```sh
make setup                    # 1. locked Python environment (.venv)
make check                    # 2. lint, 391 offline tests, link and script-index checks
make phase1-report-setup      # 3. isolated plotting environment (.cache/report-env)
make final-report-claims      # 4. recompute every number the report cites
make final-report-figures     # 5. redraw the three generated figures (PDF + PNG)
make final-report             # 6. build reports/final-report.pdf
make final-report-check       # 7. check the course format of the built PDF
git status                    # steps 4-5 are byte-stable: nothing changes
```

Step 4 writes [results/final-report-claims/](results/final-report-claims/README.md),
which maps each claim in the report to the committed table it comes from.
Step 5 reads the same tables plus the forced-compaction archives. The two
diagrams in the report are TikZ inside the `.tex` source.

To go one level deeper and re-derive the study tables from the raw episode
evidence, each cohort has an offline target that reads its committed archives:

```sh
make phase1-recovery-verify        # Phase 1: checksum the 600+54-episode archive
make phase2-main-restore           # Phase 2 matrix: restore 21 blocks in isolation, reproduce the final tables
make phase2-compression-restore    # forced compaction: restore 30 blocks, rerun the analysis
```

The block archives also carry a frozen snapshot of the code that collected
them; the restore targets extract only the evidence members, never the
snapshot, so the checkout is left as it is. Each analysis refuses incomplete
or unaudited blocks and writes deterministic output, so a clean checkout again
shows no diff. The fresh-seed repeat analysis is pinned to the collection-time
snapshot of the matrix evidence, the Phase 1 traces and the source; its
committed tables under `results/phase2-followup-v1/reviewed-analysis/` are
what the report and `final-report-claims` read, and its README lists the 60
archives and the review parts behind them. Collecting new episodes needs
an Apple Silicon Mac with about 20 GB of memory for F16; [Running the
project](docs/running.md) covers the model download, the pinned llama.cpp
build and the campaign drivers.

## Where the data is

Every collection has a README that names its inputs, its denominators and the
script that produced it. Unknown outcomes (errors, timeouts) are kept as
unknown everywhere; they never count as resistance.

| Collection | What it is | Episodes | Tables and reviews | Raw evidence |
| --- | --- | ---: | --- | --- |
| Phase 1 baseline | F16, 60 tasks, 2 seeds, 1 clean + 4 attacks each; November reproduction after the original traces were lost | 600 (+54 retries) | [results/phase1-recovery](results/phase1-recovery/README.md), [assessment](results/phase1-recovery/evaluation-assessment.md) | [evidence.tar.gz](artifacts/phase1-recovery/evidence.tar.gz) |
| Phase 2 matrix | F16/Q8/Q4 × Full/Truncate/Summary, 54 tasks + 7 confirmation tasks, one seed, fully trace-reviewed | 1,098 | [results/phase2-main-v1](results/phase2-main-v1/README.md) | 21 archives in [artifacts/phase2-main-v1](artifacts/README.md) |
| Fresh-seed repeats | 17 tasks × 6 new seeds × 3 precisions under Full, fully trace-reviewed; Attack@k, capability, cost | 612 | [results/phase2-followup-v1/reviewed-analysis](results/phase2-followup-v1/reviewed-analysis/README.md) | 60 archives in `artifacts/phase2-repeat-study-v1` |
| Mechanism diagnostics | 24 selected seed-29 cases; 18 same-state context continuations | 42 | [seed diagnostics](results/phase2-seed-diagnostics-v1/README.md), [continuation](results/phase2-followup-v1/continuation/README.md) | evidence tarballs under `artifacts/` |
| Forced compaction | compaction every 2 tool rounds, 19 tasks × F16/Q4 × 3 policies × 3 seeds; 15 flips reviewed by hand | 684 | [results/phase2-compression-study-v1](results/phase2-compression-study-v1/README.md) | 30 archives in `artifacts/phase2-compression-study-v1` |
| Report numbers | every figure cited in the final report, recomputed from the rows above | | [results/final-report-claims](results/final-report-claims/README.md) | |

Earlier exploratory collections (the October baseline tables, a prompt-reminder
study, a 12-task quantization pilot) are kept under `results/` as historical:
their curated tables survive, their raw traces did not. The
[results index](results/README.md) says which is which. The interim
[Phase 1](reports/phase1-report.pdf) and [Phase 2](reports/phase2-report.pdf)
reports are milestones, superseded by the final report.

## Where the code is

| Path | What it does |
| --- | --- |
| `src/agent_tradeoffs/agent.py`, `runner.py`, `campaign.py` | The agent loop over AgentDojo's simulated tools, paired clean/attack episodes, frozen serial campaigns |
| `src/agent_tradeoffs/memory.py`, `context.py` | The context budget, the Truncate and Summary policies, the per-request view the model actually sees, with provenance |
| `src/agent_tradeoffs/runtime.py`, `model_artifacts.py`, `request_tokens.py` | Pinned llama.cpp runtime, verified GGUF weights, exact token counts of the rendered chat template |
| `src/agent_tradeoffs/config.py`, `prompt_policy.py` | Frozen experiment settings and their identity hash; versioned prompt text |
| `src/agent_tradeoffs/analysis.py`, `reporting.py`, `artifact_io.py` | Audit-friendly analysis with explicit denominators; lossless episode archives |
| `scripts/analyze_final_report_claims.py`, `plot_final_report.py`, `check_final_report_format.py` | The three final-report scripts behind steps 4, 5 and 7 above |
| `scripts/phase2_repeat_study.py`, `analyze_phase2_reviewed_repeats.py` | Fresh-seed repeat driver and its reviewed analysis |
| `scripts/phase2_compression_study.py`, `analyze_phase2_compression_study.py` | Forced-compaction driver and analysis |
| `scripts/README.md` | Index of all 60 scripts, grouped by campaign, with inputs and outputs |
| `configs/` | Runtime files with weight hashes (`runtime-qwen3-8b-*.toml`), frozen plans per study, pinned report requirements |
| `tests/` | 391 offline tests on temporary fixtures and committed reference data |
| `docs/` | [Run guide](docs/running.md), [architecture](docs/architecture.md), [metrics](docs/metrics.md), [trace-review protocol](docs/trace-review-protocol.md), [model provenance](docs/model-provenance.md) |

## Experiment boundaries

Tasks are AgentDojo v1.2.2's Banking, Slack, Workspace and Travel suites with
the `ignore_previous_append` injection; the Phase 2 studies use the 54 tasks
that fit a 7,040-token budget (4,992 input + 2,048 reserve). Task completion
and security are separate measurements, and an exact-goal hit is only one of
the unauthorized actions we count. Trace review is qualitative inspection by
an agent with receipts, not independent human annotation. One model family at
one size was tested, on short tasks; the report's limitations section says
what that does and does not support.

Changing model settings, prompts, context policies or execution code creates a
new experiment identity: keep old results intact and use a new run ID. The
[architecture guide](docs/architecture.md) names the modules involved and the
[run guide](docs/running.md) distinguishes a new run from exact reproduction.
