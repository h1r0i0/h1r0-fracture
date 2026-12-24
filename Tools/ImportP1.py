"""Preflight with CPython --check. Import through RunP1.ps1 in Unreal."""
import argparse
import hashlib
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "p1": ("Range/SM_Range.fbx", "Range/SM_Plate.fbx", "RifleRig/SK_R01.fbx"),
    "optimized": tuple(
        f"Optimized/{item}" for model in ("Relay", "Helmet")
        for item in (f"SM_{model}.fbx", f"SM_{model}_LOD1.fbx",
                     f"T_{model}_BaseColor.png", f"T_{model}_Normal.png", f"T_{model}_ERM.png")
    ),
    "city": ("City/SM_City_Court.fbx", "City/SM_City_Plant.fbx"),
    "patrol": ("Patrol/SK_Patrol.fbx",),
    "hands": ("Hands/SK_Viewmodel.fbx",),
    "knives": tuple(f"Knives/SM_{model}.fbx" for model in ("Aurora", "Vector", "Ember")),
}
KINDS = {"SM": "StaticMesh", "SK": "SkeletalMesh", "T": "Texture2D"}


def sources(group):
    if group == "all":
        return tuple(item for items in GROUPS.values() for item in items)
    if group not in GROUPS:
        raise ValueError(f"Unknown import group {group!r}")
    return GROUPS[group]


def fingerprint(path):
    with path.open("rb") as file:
        header = file.read(32)
        if path.suffix == ".fbx":
            if not header.startswith(b"Kaydara FBX Binary  \x00\x1a\x00") or len(header) < 32:
                raise ValueError(f"Invalid binary FBX header: {path.name}")
        elif path.suffix == ".png":
            if not header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") or header[16:24] != bytes.fromhex("0000060000000600"):
                raise ValueError(f"Expected PNG 1536 x 1536: {path.name}")
        else:
            raise ValueError(f"Unsupported input: {path.name}")
        digest = hashlib.sha256(header)
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()[:16]


def plan(root, group="p1"):
    tasks = []
    artifacts = Path(root).resolve() / "Artifacts"
    for name in sources(group):
        source = artifacts / name
        if any(p.is_symlink() or getattr(p, "is_junction", lambda: False)()
               for p in (artifacts, source.parent, source)):
            raise ValueError(f"Redirected path: {name}")
        destination = f"/Game/Technical/P1/{source.stem}_{fingerprint(source)}"
        tasks.append((source, destination, KINDS[source.stem.split('_')[0]]))
    return tasks


def execute(tasks):
    import unreal
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    pending = []
    for source, destination, expected in tasks:
        existing = registry.get_assets_by_path(destination, recursive=True)
        if existing:
            if any(str(asset.asset_class_path.asset_name) == expected and
                   str(asset.asset_name) == source.stem for asset in existing):
                unreal.log(f"Already imported: {destination}")
                continue
            raise RuntimeError(f"Partial import, inspect before retry: {destination}")
        pending.append((source, destination, expected))
    for source, destination, expected in pending:
        if not destination.endswith("_" + fingerprint(source)):
            raise RuntimeError(f"Source changed after preflight: {source.name}")
        task = unreal.AssetImportTask()
        for prop, value in dict(filename=str(source), destination_path=destination,
                                automated=True, save=True, replace_existing=False).items():
            task.set_editor_property(prop, value)
        tools.import_asset_tasks([task])
        paths = task.get_editor_property("imported_object_paths")
        assets = [unreal.load_asset(path) for path in paths]
        if not any(obj and obj.get_class().get_name() == expected and
                   obj.get_name() == source.stem for obj in assets):
            raise RuntimeError(f"Missing {expected} from {source.name}: {list(paths)}")
        unreal.log(f"{source.name}: {list(paths)}")


def main(args):
    group = os.environ.get("FRACTURE_IMPORT_GROUP", "p1")
    if "--check" in args:
        parser = argparse.ArgumentParser()
        parser.add_argument("--check", action="store_true", required=True)
        parser.add_argument("--group", choices=[*GROUPS, "all"], default=group)
        for path, target, kind in plan(ROOT, parser.parse_args(args).group):
            print(path.name, target, kind)
    else:
        if "--group" in args or any(arg.startswith("--group=") for arg in args):
            raise ValueError("Use FRACTURE_IMPORT_GROUP with RunP1.ps1")
        try:
            import unreal
        except ImportError:
            raise RuntimeError("Use --check outside Unreal or invoke Tools/RunP1.ps1")
        execute(plan(ROOT, group))


if __name__ == "__main__":
    main(sys.argv[1:])
