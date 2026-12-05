#!/usr/bin/env python3
"""Build and index BC Tools with Blender's extension commands."""

import argparse
import json
import shutil
import subprocess
import tempfile
import tomllib
import zipfile
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parent


def run(*args, cwd=None):
    subprocess.run([str(arg) for arg in args], cwd=cwd, check=True)


def manifest_in_zip(path):
    with zipfile.ZipFile(path) as archive:
        return tomllib.loads(archive.read("blender_manifest.toml").decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", required=True, type=Path, help="Path to blender executable")
    parser.add_argument("--source", required=True, type=Path, help="Clean bc_tools git checkout")
    args = parser.parse_args()
    source = args.source.resolve()
    blender = args.blender.resolve()
    if not blender.is_file():
        raise ValueError(f"Blender executable not found: {blender}")
    git_root = subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], cwd=source, text=True
    ).strip()
    if Path(git_root).resolve() != source:
        raise ValueError("Source must be the root of a git checkout")
    status = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=all"], cwd=source, text=True
    )
    if status:
        raise ValueError("Source checkout must be clean, including untracked files")
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z"], cwd=source
    ).decode("utf-8").split("\0")
    files = [
        Path(name) for name in tracked if name and (
            name == "blender_manifest.toml"
            or ("/" not in name and name.endswith(".py"))
            or (name.startswith("edge_slice/") and name.endswith(".py"))
        )
    ]
    if Path("blender_manifest.toml") not in files or Path("__init__.py") not in files:
        raise ValueError("Source is missing tracked manifest or entrypoint")
    with (source / "blender_manifest.toml").open("rb") as stream:
        manifest = tomllib.load(stream)
    if manifest["id"] != "bc_tools":
        raise ValueError("This publisher only supports the bc_tools extension")

    for archive in ROOT.glob("*.zip"):
        previous = manifest_in_zip(archive)
        if (previous["id"], previous["version"]) == (manifest["id"], manifest["version"]):
            raise ValueError(f"Version already published in {archive.name}; bump the source version")

    with tempfile.TemporaryDirectory(prefix="bc-tools-publish-") as tmp:
        temp = Path(tmp)
        package = temp / "package"
        repository = temp / "repository"
        package.mkdir()
        repository.mkdir()
        for path in files:
            target = package / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / path, target)

        command = (blender, "--factory-startup", "--command", "extension")
        run(*command, "validate", package)
        run(*command, "build", "--source-dir", package, "--output-dir", repository)
        built = list(repository.glob("*.zip"))
        if len(built) != 1:
            raise ValueError("Expected Blender to build exactly one ZIP")
        archive = built[0]
        run(*command, "validate", archive)
        if (ROOT / archive.name).exists():
            raise ValueError(f"Archive already exists: {archive.name}")
        if (ROOT / "index.json").exists():
            index = json.loads((ROOT / "index.json").read_text(encoding="utf-8"))
            for entry in index["data"]:
                if entry["id"] == manifest["id"]:
                    continue
                url = entry["archive_url"]
                name = unquote(url.removeprefix("./"))
                if not url.startswith("./") or Path(name).name != name or not name.endswith(".zip"):
                    raise ValueError(f"Unsupported existing archive URL: {url}")
                shutil.copyfile(ROOT / name, repository / name)
        run(*command, "server-generate", "--repo-dir", repository)
        index = json.loads((repository / "index.json").read_text(encoding="utf-8"))
        if not any(item["id"] == manifest["id"] and item["version"] == manifest["version"]
                   for item in index["data"]):
            raise ValueError("Generated index does not contain the new extension version")
        shutil.copyfile(archive, ROOT / archive.name)
        shutil.copyfile(repository / "index.json", ROOT / "index.json")
        print(f"Built {archive.name} and updated index.json. Review before publishing.")


if __name__ == "__main__":
    main()
