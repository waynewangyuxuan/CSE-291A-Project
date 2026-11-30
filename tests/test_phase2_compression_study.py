"""Forced-compaction arms reuse frozen main arms, add only the round trigger, freeze immutably."""

import importlib
import json
import shutil
from contextlib import nullcontext
from pathlib import Path

import pytest
from pydantic import ValidationError

from agent_tradeoffs.runner import implementation_identity

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def study(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(REPO / "scripts"))
    module = importlib.import_module("phase2_compression_study")
    for name in (
        "configs/phase2-main-v1",
        "configs/phase2-calibration",
        "results/phase2-calibration",
    ):
        shutil.copytree(REPO / name, tmp_path / name)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module.evidence, "local_runtime_hashes", lambda: {})
    monkeypatch.setattr(module.evidence, "formal_locks", nullcontext)
    parent = module.frozen_parent()
    banking = sorted(
        {(suite, task) for suite, task, _, _ in parent["templates"] if suite == "banking"}
    )[:2]
    selection = module.Selection(
        schema_version=1,
        purpose="test",
        seeds=[41, 53],
        precisions=["f16", "q4"],
        policies=["full", "truncate", "summary"],
        trigger_rounds=2,
        keep_rounds=1,
        tasks=[{"suite": suite, "task": task} for suite, task in banking],
    )
    return module, selection, parent, tmp_path / "artifacts/phase2-compression-study-test"


def test_blocks_add_only_the_round_trigger_seed_and_owned_paths(study):
    module, selection, parent, root = study
    files, matrix = module.derive(selection, root, parent)
    assert len(matrix["blocks"]) == 4
    assert sum(b["expected_episodes"] for b in matrix["blocks"]) == 2 * 2 * 2 * 3 * 2
    assert matrix["implementation"] == implementation_identity()
    assert matrix["parent"]["implementation"] == parent["implementation"]
    orders = set()
    for block in matrix["blocks"]:
        plan = json.loads(files[f"configs/{block['block_id']}.json"])
        orders.add(tuple(plan["policy_order"]))
        for run in plan["runs"]:
            key = (run["suite"], run["user_task_id"], run["precision"], run["policy"])
            original = parent["templates"][key][1]["config"]
            config = run["config"]
            context = config["context"]
            assert config["model"]["seed"] == plan["seed"]
            assert config["runner"]["output_root"].startswith(str(root / block["block_id"]))
            assert context["max_context_tokens"] == 7040
            if run["policy"] == "full":
                assert context == original["context"]
            else:
                assert (context["trigger_rounds"], context["keep_rounds"]) == (2, 1)
                unchanged = {
                    k: v
                    for k, v in original["context"].items()
                    if k not in {"trigger_rounds", "keep_rounds", "runtime_metadata_path"}
                }
                assert {k: context[k] for k in unchanged} == unchanged
            if run["policy"] == "summary":
                assert context["runtime_metadata_path"] == str(
                    root / "runtime/summarizer/server.json"
                )
            stripped = {k: v for k, v in config.items() if k not in {"model", "runner", "context"}}
            assert stripped == {
                k: v for k, v in original.items() if k not in {"model", "runner", "context"}
            }
    assert len(orders) > 1


def test_preparation_is_immutable_and_tracks_its_selection(study):
    module, selection, parent, root = study
    selection_path = Path("selection.json")
    selection_path.write_text(selection.model_dump_json(indent=2))
    first = module.materialize(root, selection_path)
    assert first == {"status": "prepared_not_launched", "blocks": 4, "episodes": 48}
    assert module.materialize(root, selection_path) == first
    module.inspect(root)
    selection_path.write_text(selection.model_copy(update={"seeds": [41, 67]}).model_dump_json())
    with pytest.raises(ValueError, match="Selection changed"):
        module.inspect(root)


def test_selection_rejects_historical_seeds_bad_triggers_and_missing_arms(study):
    module, selection, parent, root = study
    with pytest.raises(ValidationError, match="historical"):
        selection.model_copy(update={"seeds": [17]}).model_validate(
            selection.model_copy(update={"seeds": [17]}).model_dump()
        )
    with pytest.raises(ValidationError, match="keep_rounds"):
        module.Selection.model_validate({**selection.model_dump(), "keep_rounds": 2})
    with pytest.raises(ValueError, match="No frozen main arm"):
        module.derive(
            module.Selection.model_validate(
                {**selection.model_dump(), "tasks": [{"suite": "travel", "task": "user_task_0"}]}
            ),
            root,
            parent,
        )
