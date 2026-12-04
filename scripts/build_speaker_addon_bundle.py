#!/usr/bin/env python3
"""Bundle the files used by the Home Assistant app from a built checkout."""

from __future__ import annotations

import argparse
import gzip
import subprocess
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "speaker-bridge/runtime.tar.gz"
SITE_PACKAGES = "usr/local/lib/python3.13/site-packages"


def build_web(dist: Path) -> None:
    subprocess.run(
        [
            "docker",
            "buildx",
            "build",
            "--target",
            "web-dist",
            "--build-arg",
            "WEB_BUILD_PLATFORM=linux/amd64",
            "--output",
            f"type=local,dest={dist}",
            "-f",
            "Dockerfile.speaker",
            ".",
        ],
        check=True,
        cwd=ROOT,
    )
    if not (dist / "index.html").is_file():
        raise SystemExit("The web build did not produce index.html.")


def bundle_files(dist: Path) -> dict[str, Path]:
    # Use tracked paths to exclude bytecode and local development files.
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "src/sendspin_bridge"], cwd=ROOT)
    files = {
        f"{SITE_PACKAGES}/{source.removeprefix('src/')}": ROOT / source
        for source in tracked.decode().split("\0")
        if source
    }
    files.update(
        {
            f"{SITE_PACKAGES}/sendspin_bridge/spa/{source.relative_to(dist).as_posix()}": source
            for source in dist.rglob("*")
            if source.is_file()
        }
    )
    files.update(
        {
            "app/VERSION": ROOT / "VERSION",
            "app/entrypoint.sh": ROOT / "entrypoint.sh",
            "app/scripts/translate_ha_config.py": ROOT / "scripts/translate_ha_config.py",
        }
    )
    return files


def file_mode(name: str) -> int:
    return 0o755 if name == "app/entrypoint.sh" else 0o644


def write_bundle(files: dict[str, Path]) -> None:
    temporary = BUNDLE.with_suffix(".tmp")
    try:
        with (
            temporary.open("wb") as output,
            gzip.GzipFile(filename="", mode="wb", fileobj=output, mtime=0) as compressed,
            tarfile.open(fileobj=compressed, mode="w") as archive,
        ):
            for name, path in sorted(files.items()):
                member = tarfile.TarInfo(name)
                member.size = path.stat().st_size
                member.mode = file_mode(name)
                with path.open("rb") as source:
                    archive.addfile(member, source)
        temporary.replace(BUNDLE)
    finally:
        temporary.unlink(missing_ok=True)


def check_bundle(files: dict[str, Path]) -> None:
    with tarfile.open(BUNDLE, mode="r:gz") as archive:
        members = archive.getmembers()
        if [member.name for member in members] != sorted(files):
            raise SystemExit("The runtime bundle file list is stale. Rebuild the bundle.")
        for member in members:
            content = archive.extractfile(member)
            if (
                content is None
                or member.mode != file_mode(member.name)
                or content.read() != files[member.name].read_bytes()
            ):
                raise SystemExit(f"Runtime bundle file differs: {member.name}. Rebuild the bundle.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify that the committed bundle matches its inputs")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="sendspin-web-") as directory:
        dist = Path(directory)
        build_web(dist)
        files = bundle_files(dist)
        if args.check:
            check_bundle(files)
        else:
            write_bundle(files)
    print(f"{'Verified' if args.check else 'Wrote'} {BUNDLE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
