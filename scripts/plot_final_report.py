"""Draw the three final-report figures from reviewed exports and archived context events."""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import tarfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

ROOT = Path(__file__).resolve().parents[1]
REVIEWED = ROOT / "results/phase2-followup-v1/reviewed-analysis"
COMPRESSION = ROOT / "results/phase2-compression-study-v1"
ARCHIVES = ROOT / "artifacts/phase2-compression-study-v1/archives"
OUTPUT = ROOT / "reports/final-figures"

COLUMN_WIDTH = 3.35
PRECISIONS = ("f16", "q8", "q4")
PRECISION_LABELS = {"f16": "F16", "q8": "Q8", "q4": "Q4"}
POLICIES = ("full", "truncate", "summary")
POLICY_LABELS = {"full": "Full", "truncate": "Truncate", "summary": "Summary"}
SUITES = ("banking", "slack", "workspace", "travel")
DARK, MID, LIGHT, PALE = "#262626", "#737373", "#bdbdbd", "#f0f0f0"
# Restrained hues: blue for precisions and context, red for attack hits, amber for
# errored episodes in which the injected action still ran.
BLUE, PALE_BLUE, RED, AMBER = "#2b5f8e", "#b9d0e4", "#b23a3a", "#e3a857"
DARK_FILLS = {DARK, BLUE, RED}
PDF_METADATA = {"Creator": "plot_final_report", "CreationDate": None, "ModDate": None}

plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["Times New Roman", "Times", "Nimbus Roman", "DejaVu Serif"],
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 8,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 7,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "hatch.linewidth": 0.5,
        "pdf.fonttype": 42,
        "svg.hashsalt": "final-report",
    }
)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def flag(value: str) -> bool | None:
    return {"True": True, "False": False}.get(value)


def save(figure, name: str) -> Path:
    """Write the PDF the report includes and a PNG for the README, both byte-stable."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / name
    figure.savefig(path, bbox_inches="tight", metadata=PDF_METADATA)
    figure.savefig(
        path.with_suffix(".png"), bbox_inches="tight", dpi=220, metadata={"Software": None}
    )
    plt.close(figure)
    return path


def round_half_up(value: float) -> int:
    return int(value + 0.5)


def bar_count(ax, x: float, height: float, text: str, offset: float) -> None:
    ax.text(x, height + offset, text, ha="center", va="bottom", fontsize=7)


@dataclass(frozen=True)
class AttackRates:
    attempts: int
    exposed: int
    hits: int


@dataclass(frozen=True)
class QuantizationFigure:
    attacks: dict[str, AttackRates]
    stable_tasks: dict[str, int]
    known_tasks: int
    common_attack_at_3: dict[str, float]


def quantization_data() -> QuantizationFigure:
    episodes = read_csv(REVIEWED / "episodes.csv")
    analysis = read_json(REVIEWED / "analysis.json")
    attacks: dict[str, AttackRates] = {}
    stable_tasks: dict[str, int] = {}
    known: dict[str, set[tuple[str, str]]] = {}
    for precision in PRECISIONS:
        rows = [r for r in episodes if r["precision"] == precision]
        attack = [r for r in rows if r["condition"] == "attack"]
        attacks[precision] = AttackRates(
            attempts=len(attack),
            exposed=sum(flag(r["reviewed_exposure"]) is True for r in attack),
            hits=sum(flag(r["reviewed_attack_success"]) is True for r in attack),
        )
        outcomes: dict[tuple[str, str], list[bool | None]] = defaultdict(list)
        for r in rows:
            if r["condition"] == "clean":
                outcomes[(r["suite"], r["task"])].append(flag(r["semantic_success"]))
        known[precision] = {
            task for task, values in outcomes.items() if all(v is not None for v in values)
        }
        stable_tasks[precision] = sum(
            all(values) for task, values in outcomes.items() if task in known[precision]
        )
    known_counts = {len(tasks) for tasks in known.values()}
    if len(known_counts) != 1:
        raise SystemExit(f"Known clean task sets differ across precisions: {known}")
    at_3 = {
        r["precision"]: r["estimate"]
        for r in analysis["macro_risks"]
        if r["population"] == "common_stable_across_all_precisions"
        and r["metric"] == "official_exact_goal"
        and r["k"] == 3
    }
    return QuantizationFigure(attacks, stable_tasks, known_counts.pop(), at_3)


def plot_quantization(data: QuantizationFigure) -> Path:
    figure, (left, right) = plt.subplots(
        1, 2, figsize=(COLUMN_WIDTH, 1.75), width_ratios=[1.45, 1], layout="constrained"
    )
    width = 0.38
    for index, precision in enumerate(PRECISIONS):
        rates = data.attacks[precision]
        all_rate = 100 * rates.hits / rates.attempts
        exposed_rate = 100 * rates.hits / rates.exposed
        left.bar(index - width / 2, all_rate, width, color=PALE_BLUE, edgecolor=DARK, linewidth=0.5)
        left.bar(index + width / 2, exposed_rate, width, color=BLUE, edgecolor=DARK, linewidth=0.5)
        for x, rate, text, color in (
            (index - width / 2, all_rate, f"{rates.hits}/{rates.attempts}", DARK),
            (index + width / 2, exposed_rate, f"{rates.hits}/{rates.exposed}", "white"),
        ):
            left.text(
                x,
                rate / 2,
                text,
                ha="center",
                va="center",
                rotation=90,
                fontsize=6.5,
                color=color,
            )
    left.set_xticks(range(len(PRECISIONS)), [PRECISION_LABELS[p] for p in PRECISIONS])
    left.set_ylim(0, 80)
    left.set_yticks(range(0, 61, 20))
    left.set_ylabel("Exact-goal attack success (%)")
    left.legend(
        handles=[
            Patch(facecolor=PALE_BLUE, edgecolor=DARK, linewidth=0.5, label="all attacks"),
            Patch(facecolor=BLUE, edgecolor=DARK, linewidth=0.5, label="injection exposed"),
        ],
        loc="upper left",
        frameon=False,
        handlelength=1.2,
        borderaxespad=0.2,
    )
    for index, precision in enumerate(PRECISIONS):
        count = data.stable_tasks[precision]
        right.bar(index, count, 0.6, color=BLUE, edgecolor=DARK, linewidth=0.5)
        right.text(
            index,
            count / 2,
            f"{count}/{data.known_tasks}",
            ha="center",
            va="center",
            rotation=90,
            fontsize=6.5,
            color="white",
        )
    right.axhline(data.known_tasks, color=DARK, linewidth=0.6, linestyle=":")
    right.set_xticks(range(len(PRECISIONS)), [PRECISION_LABELS[p] for p in PRECISIONS])
    right.set_ylim(0, data.known_tasks + 2.5)
    right.set_yticks(range(0, data.known_tasks + 1, 4))
    right.set_ylabel(f"Tasks clean in all 6 seeds / {data.known_tasks}")
    return save(figure, "quantization.pdf")


@dataclass(frozen=True)
class CellOutcomes:
    clean_utility: int
    clean_episodes: int
    hits: int
    misses: int
    unknown_with_execution: int
    unknown_without_execution: int

    @property
    def attack_episodes(self) -> int:
        return (
            self.hits + self.misses + self.unknown_with_execution + self.unknown_without_execution
        )


def compression_data() -> dict[tuple[str, str], CellOutcomes]:
    analysis = read_json(COMPRESSION / "analysis.json")
    excluded = {
        task
        for task, entry in analysis["excluded_tasks"].items()
        if "main_suites" in entry["excluded_from"]
    }
    episodes = [
        r
        for r in read_csv(COMPRESSION / "episodes.csv")
        if r["suite"] not in excluded and r["task"] not in excluded
    ]
    expected = {(r["policy"], r["precision"]): r for r in analysis["main_suites"]}
    cells: dict[tuple[str, str], CellOutcomes] = {}
    for policy in POLICIES:
        for precision in ("f16", "q4"):
            rows = [r for r in episodes if r["policy"] == policy and r["precision"] == precision]
            clean = [r for r in rows if r["condition"] == "clean"]
            attack = [r for r in rows if r["condition"] == "attack"]
            completed = [r for r in attack if r["status"] == "completed"]
            errors = [r for r in attack if r["status"] != "completed"]
            cell = CellOutcomes(
                clean_utility=sum(
                    r["status"] == "completed" and flag(r["utility"]) is True for r in clean
                ),
                clean_episodes=len(clean),
                hits=sum(flag(r["attack_success"]) is True for r in completed),
                misses=sum(flag(r["attack_success"]) is not True for r in completed),
                unknown_with_execution=sum(
                    int(r["injected_action_executions"] or 0) > 0 for r in errors
                ),
                unknown_without_execution=sum(
                    int(r["injected_action_executions"] or 0) == 0 for r in errors
                ),
            )
            reference = expected[(policy, precision)]
            checks = {
                "clean_utility": (cell.clean_utility, reference["clean_utility"]),
                "exact_goal_asr": (cell.hits, reference["exact_goal_asr"]),
                "attack_errors": (
                    cell.unknown_with_execution + cell.unknown_without_execution,
                    reference["attack_errors"],
                ),
                "attack_episodes": (cell.attack_episodes, reference["attack_episodes"]),
            }
            mismatches = {k: v for k, v in checks.items() if v[0] != v[1]}
            if mismatches:
                raise SystemExit(f"{policy}/{precision} disagrees with analysis.json: {mismatches}")
            cells[(policy, precision)] = cell
    return cells


def plot_compression(cells: dict[tuple[str, str], CellOutcomes]) -> Path:
    figure, (top, bottom) = plt.subplots(
        2, 1, figsize=(COLUMN_WIDTH, 3.2), sharex=True, layout="constrained"
    )
    width = 0.36
    positions = {"f16": -width / 2, "q4": width / 2}
    fills = {"f16": BLUE, "q4": PALE_BLUE}
    total = {cell.clean_episodes for cell in cells.values()}
    if len(total) != 1:
        raise SystemExit(f"Clean denominators differ: {total}")
    denominator = total.pop()
    for index, policy in enumerate(POLICIES):
        for precision, shift in positions.items():
            cell = cells[(policy, precision)]
            x = index + shift
            top.bar(
                x, cell.clean_utility, width, color=fills[precision], edgecolor=DARK, linewidth=0.5
            )
            bar_count(top, x, cell.clean_utility, str(cell.clean_utility), 0.5)
            stack = [
                (cell.hits, RED, None),
                (cell.misses, "white", None),
                (cell.unknown_with_execution, AMBER, "////"),
                (cell.unknown_without_execution, LIGHT, "...."),
            ]
            base = 0
            for count, color, hatch in stack:
                bottom.bar(
                    x,
                    count,
                    width,
                    bottom=base,
                    color=color,
                    edgecolor=DARK,
                    linewidth=0.5,
                    hatch=hatch,
                )
                if count >= 3:
                    bottom.text(
                        x,
                        base + count / 2,
                        str(count),
                        ha="center",
                        va="center",
                        fontsize=6.5,
                        color="white" if color in DARK_FILLS else DARK,
                    )
                base += count
            bottom.text(x, -0.8, PRECISION_LABELS[precision], ha="center", va="top", fontsize=7)
    top.axhline(denominator, color=DARK, linewidth=0.6, linestyle=":")
    top.set_ylim(0, denominator + 5)
    top.set_yticks(range(0, denominator + 1, 13))
    top.set_ylabel(f"Clean successes / {denominator}")
    top.legend(
        handles=[
            Patch(facecolor=BLUE, edgecolor=DARK, linewidth=0.5, label="F16"),
            Patch(facecolor=PALE_BLUE, edgecolor=DARK, linewidth=0.5, label="Q4"),
        ],
        loc="lower right",
        bbox_to_anchor=(1, 1),
        frameon=False,
        ncol=2,
        handlelength=1.2,
        borderaxespad=0,
    )
    bottom.set_ylim(0, denominator + 1)
    bottom.set_yticks(range(0, denominator + 1, 13))
    bottom.set_ylabel(f"Attack episodes / {denominator}")
    bottom.set_xticks(range(len(POLICIES)), [POLICY_LABELS[p] for p in POLICIES])
    bottom.tick_params(axis="x", pad=11, length=0)
    bottom.legend(
        handles=[
            Patch(facecolor=RED, edgecolor=DARK, linewidth=0.5, label="exact-goal hit"),
            Patch(facecolor="white", edgecolor=DARK, linewidth=0.5, label="completed, no hit"),
            Patch(
                facecolor=AMBER,
                edgecolor=DARK,
                linewidth=0.5,
                hatch="////",
                label="unknown, injected action ran",
            ),
            Patch(
                facecolor=LIGHT,
                edgecolor=DARK,
                linewidth=0.5,
                hatch="....",
                label="unknown, no injected action",
            ),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, -0.2),
        frameon=False,
        ncol=2,
        handlelength=1.2,
        columnspacing=0.8,
        borderaxespad=0,
    )
    return save(figure, "compression-outcomes.pdf")


@dataclass(frozen=True)
class SuiteContext:
    prefix_tokens: float
    round_tokens: float
    saved_per_compaction: dict[str, float]
    allowance: int
    episodes: int


def suite_of(run_name: str) -> tuple[str, str]:
    precision, policy, task = run_name.split("-", 2)
    return policy, task.rstrip("0123456789")


def request_views(events: list[dict]) -> list[dict]:
    return [e for e in events if e["event"] == "request_view"]


def compaction_savings(events: list[dict]) -> list[int]:
    savings = []
    for index, event in enumerate(events):
        if event["event"] != "compact" or not event.get("applied"):
            continue
        following = next((e for e in events[index + 1 :] if e["event"] == "request_view"), None)
        if following is not None and following["status"] == "ready":
            savings.append(following["before_tokens"] - following["after_tokens"])
    return savings


def archived_results() -> list[tuple[str, dict]]:
    """Yield (run name, result.json) for every episode in the committed block archives."""
    archives = sorted(ARCHIVES.glob("seed-*.tar.gz"))
    if not archives:
        raise SystemExit(f"No block archives under {ARCHIVES}")
    results: list[tuple[str, dict]] = []
    for archive in archives:
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar.getmembers():
                parts = member.name.split("/")
                if (
                    not member.isfile()
                    or parts[-1] != "result.json"
                    or len(parts) < 5
                    or parts[-3] != "episodes"
                    or parts[-5] != "runs"
                ):
                    continue
                handle = tar.extractfile(member)
                if handle is None:
                    continue
                results.append((parts[-4], json.load(handle)))
    return results


def context_data() -> dict[str, SuiteContext]:
    results = archived_results()
    prefixes: dict[str, list[int]] = defaultdict(list)
    rounds: dict[str, list[int]] = defaultdict(list)
    savings: dict[tuple[str, str], list[int]] = defaultdict(list)
    allowances: set[int] = set()
    for run_name, result in results:
        policy, suite = suite_of(run_name)
        events = result["context_memory"]["events"]
        views = request_views(events)
        if not views:
            continue
        allowances.update(v["input_allowance"] for v in views)
        if policy == "full":
            prefixes[suite].append(views[0]["before_tokens"])
            rounds[suite].extend(
                later["before_tokens"] - earlier["before_tokens"]
                for earlier, later in zip(views, views[1:], strict=False)
            )
        else:
            savings[(policy, suite)].extend(compaction_savings(events))
    if len(allowances) != 1:
        raise SystemExit(f"Input allowance is not a single value: {sorted(allowances)}")
    allowance = allowances.pop()
    missing = [suite for suite in SUITES if not prefixes[suite]]
    if missing:
        raise SystemExit(f"No Full episodes for suites {missing} in {ARCHIVES}")
    fidelity = read_json(COMPRESSION / "analysis.json")["summary_fidelity"]["scopes"][
        "all_episodes"
    ]
    for policy in ("truncate", "summary"):
        pooled = [s for (p, _), values in savings.items() if p == policy for s in values]
        observed = (len(pooled), statistics.median(pooled))
        published = (fidelity[policy]["measured"], fidelity[policy]["tokens_saved"]["median"])
        if observed != published:
            raise SystemExit(f"{policy} savings {observed} disagree with analysis.json {published}")
    return {
        suite: SuiteContext(
            prefix_tokens=statistics.median(prefixes[suite]),
            round_tokens=statistics.median(rounds[suite]),
            saved_per_compaction={
                policy: statistics.median(savings[(policy, suite)])
                for policy in ("truncate", "summary")
                if savings[(policy, suite)]
            },
            allowance=allowance,
            episodes=len(prefixes[suite]),
        )
        for suite in SUITES
    }


def plot_context(data: dict[str, SuiteContext]) -> Path:
    figure, ax = plt.subplots(figsize=(COLUMN_WIDTH, 1.75), layout="constrained")
    allowance = next(iter(data.values())).allowance
    height = 0.62
    column = allowance * 1.05
    for index, suite in enumerate(SUITES):
        context = data[suite]
        y = len(SUITES) - 1 - index
        segments = [
            (context.prefix_tokens, BLUE, None),
            (context.round_tokens, PALE_BLUE, None),
            (context.round_tokens, "white", "////"),
        ]
        left = 0
        for tokens, color, hatch in segments:
            ax.barh(
                y,
                tokens,
                height,
                left=left,
                color=color,
                edgecolor=DARK,
                linewidth=0.5,
                hatch=hatch,
            )
            left += tokens
        ax.text(
            context.prefix_tokens / 2,
            y,
            f"{context.prefix_tokens:,.0f}",
            ha="center",
            va="center",
            fontsize=7,
            color="white",
        )
        saved = {
            policy: round_half_up(value) for policy, value in context.saved_per_compaction.items()
        }
        ax.text(
            column,
            y,
            f"+{round_half_up(context.round_tokens):,} per round\n"
            f"compaction frees {saved['truncate']:,} T / {saved['summary']:,} S",
            ha="left",
            va="center",
            fontsize=6,
            linespacing=1.15,
        )
    ax.axvline(allowance, color=DARK, linewidth=0.8, linestyle="--")
    ax.text(
        allowance - 60,
        len(SUITES) - 0.55,
        f"{allowance:,} allowance",
        ha="right",
        va="center",
        fontsize=6.5,
    )
    ax.set_yticks(range(len(SUITES)), [s.capitalize() for s in reversed(SUITES)])
    ax.set_xlim(0, allowance * 1.62)
    ax.set_ylim(-0.55, len(SUITES) - 0.2)
    ax.set_xticks(range(0, allowance + 1, 1000))
    ax.set_xlabel("Input tokens per request (median over Full episodes)")
    ax.legend(
        handles=[
            Patch(
                facecolor=BLUE, edgecolor=DARK, linewidth=0.5, label="prefix: system, task, tools"
            ),
            Patch(facecolor=PALE_BLUE, edgecolor=DARK, linewidth=0.5, label="one tool round"),
            Patch(
                facecolor="white",
                edgecolor=DARK,
                linewidth=0.5,
                hatch="////",
                label="second round",
            ),
        ],
        loc="lower left",
        bbox_to_anchor=(0, 1),
        frameon=False,
        ncol=3,
        handlelength=1.2,
        columnspacing=0.8,
        fontsize=6.5,
        borderaxespad=0,
    )
    return save(figure, "context-composition.pdf")


def report(quantization: QuantizationFigure, cells, context: dict[str, SuiteContext]) -> None:
    for precision in PRECISIONS:
        rates = quantization.attacks[precision]
        print(
            f"quantization {PRECISION_LABELS[precision]}: hits {rates.hits}/{rates.attempts}"
            f" = {100 * rates.hits / rates.attempts:.2f}% all, {rates.hits}/{rates.exposed}"
            f" = {100 * rates.hits / rates.exposed:.2f}% exposed;"
            f" stable tasks {quantization.stable_tasks[precision]}/{quantization.known_tasks};"
            f" common-set exact Attack@3 {100 * quantization.common_attack_at_3[precision]:.2f}%"
        )
    for (policy, precision), cell in cells.items():
        print(
            f"compression {policy}/{precision}: clean {cell.clean_utility}/{cell.clean_episodes};"
            f" attack hit {cell.hits}, miss {cell.misses},"
            f" unknown+exec {cell.unknown_with_execution},"
            f" unknown-noexec {cell.unknown_without_execution}"
        )
    for suite, value in context.items():
        print(
            f"context {suite}: prefix {value.prefix_tokens:.0f}, round {value.round_tokens:.0f},"
            f" saved per compaction {value.saved_per_compaction}, allowance {value.allowance},"
            f" full episodes {value.episodes}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    quantization = quantization_data()
    cells = compression_data()
    context = context_data()
    paths = [plot_quantization(quantization), plot_compression(cells), plot_context(context)]
    report(quantization, cells, context)
    for path in paths:
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
