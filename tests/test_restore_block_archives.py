import io
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import restore_block_archives as restore_module  # noqa: E402


def build_archive(path: Path, members: dict[str, bytes]) -> None:
    with tarfile.open(path, "w:gz") as bundle:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            bundle.addfile(info, io.BytesIO(data))


def test_only_prefixed_regular_files_are_written(tmp_path: Path) -> None:
    archive = tmp_path / "block.tar.gz"
    build_archive(
        archive,
        {
            "artifacts/study/block/result.json": b"{}",
            "artifacts/study/block/trace.json.gz": b"gz",
            "src/package/module.py": b"print('snapshot')",
            "pyproject.toml": b"[project]",
        },
    )
    root = tmp_path / "checkout"
    (root / "src/package").mkdir(parents=True)
    (root / "src/package/module.py").write_text("print('current')")

    counts = restore_module.restore(archive, ("artifacts/study/",), root)

    assert counts == (2, 0, 2)
    assert (root / "artifacts/study/block/result.json").read_bytes() == b"{}"
    assert (root / "src/package/module.py").read_text() == "print('current')"
    assert not (root / "pyproject.toml").exists()


def test_rerun_reports_present_files_and_refuses_changed_ones(tmp_path: Path) -> None:
    archive = tmp_path / "block.tar.gz"
    build_archive(archive, {"artifacts/study/a.txt": b"one", "artifacts/study/b.txt": b"two"})
    root = tmp_path / "checkout"

    assert restore_module.restore(archive, ("artifacts/study/",), root) == (2, 0, 0)
    assert restore_module.restore(archive, ("artifacts/study/",), root) == (0, 2, 0)

    (root / "artifacts/study/b.txt").write_bytes(b"edited")
    with pytest.raises(restore_module.RestoreError, match="different content"):
        restore_module.restore(archive, ("artifacts/study/",), root)
    assert (root / "artifacts/study/b.txt").read_bytes() == b"edited"


def test_unsafe_paths_are_rejected(tmp_path: Path) -> None:
    archive = tmp_path / "block.tar.gz"
    build_archive(archive, {"artifacts/study/../../escape.txt": b"x"})
    with pytest.raises(restore_module.RestoreError, match="unsafe archive path"):
        restore_module.restore(archive, ("artifacts/study/",), tmp_path / "checkout")


def test_cli_exit_code_and_summary(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    archive = tmp_path / "block.tar.gz"
    build_archive(archive, {"artifacts/study/a.txt": b"one", "notes.md": b"skip"})
    code = restore_module.main(
        ["--archive", str(archive), "--prefix", "artifacts/study/", "--root", str(tmp_path / "out")]
    )
    captured = capsys.readouterr().out
    assert code == 0
    assert "1 written, 0 unchanged, 1 skipped" in captured
    assert (tmp_path / "out/artifacts/study/a.txt").read_bytes() == b"one"
