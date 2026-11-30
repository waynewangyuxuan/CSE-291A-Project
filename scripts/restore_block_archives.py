"""Extract evidence members from committed block archives without touching the checkout.

Block archives bundle each block's raw evidence together with a frozen snapshot
of the source, scripts, configs and lock file that collected it. Extracting one
at the repository root would overwrite tracked files with that snapshot, so this
script writes only members under the requested prefixes (regular files, no
absolute or parent-relative paths), leaves files that already match untouched,
and refuses to overwrite a file whose bytes differ.

Usage:
  python scripts/restore_block_archives.py \\
      --archive artifacts/phase2-compression-study-v1/archives/*.tar.gz \\
      --prefix artifacts/phase2-compression-study-v1/
"""

from __future__ import annotations

import argparse
import sys
import tarfile
from pathlib import Path, PurePosixPath


class RestoreError(RuntimeError):
    """A member cannot be restored safely."""


def allowed(name: str, prefixes: tuple[str, ...]) -> bool:
    return any(name.startswith(prefix) for prefix in prefixes)


def safe_destination(root: Path, name: str) -> Path:
    relative = PurePosixPath(name)
    if relative.is_absolute() or ".." in relative.parts or not relative.parts:
        raise RestoreError(f"unsafe archive path: {name}")
    path = root / Path(*relative.parts)
    if not path.resolve().is_relative_to(root.resolve()):
        raise RestoreError(f"archive path escapes the destination: {name}")
    return path


def restore(archive: Path, prefixes: tuple[str, ...], root: Path) -> tuple[int, int, int]:
    """Return (written, unchanged, skipped) member counts for one archive.

    A file that already exists with different bytes stops the restore.
    """
    written = unchanged = skipped = 0
    with tarfile.open(archive, "r:gz") as bundle:
        for member in bundle.getmembers():
            if not allowed(member.name, prefixes):
                skipped += 1
                continue
            if not member.isfile():
                raise RestoreError(f"{archive.name}: {member.name} is not a regular file")
            handle = bundle.extractfile(member)
            if handle is None:
                raise RestoreError(f"{archive.name}: cannot read {member.name}")
            data = handle.read()
            path = safe_destination(root, member.name)
            if path.exists():
                if path.is_file() and path.read_bytes() == data:
                    unchanged += 1
                    continue
                raise RestoreError(f"{path} exists with different content; not overwriting")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            written += 1
    return written, unchanged, skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, nargs="+", required=True, help="tar.gz files")
    parser.add_argument(
        "--prefix",
        action="append",
        required=True,
        help="archive path prefix to restore; repeatable; other members are skipped",
    )
    parser.add_argument("--root", type=Path, default=Path("."), help="destination root")
    args = parser.parse_args(argv)
    prefixes = tuple(args.prefix)
    total_written = total_unchanged = 0
    try:
        for archive in args.archive:
            written, unchanged, skipped = restore(archive, prefixes, args.root)
            total_written += written
            total_unchanged += unchanged
            print(f"{archive.name}: {written} written, {unchanged} unchanged, {skipped} skipped")
    except RestoreError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(
        f"restored {total_written} files under {', '.join(prefixes)};"
        f" {total_unchanged} already present"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
