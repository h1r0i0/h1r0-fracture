"""Dry run with CPython --check, or execute as an Unreal Python commandlet."""
from pathlib import Path
import hashlib
import sys

ROOT = Path(__file__).resolve().parents[1]
INPUTS = (
    ("Range/SM_Range.fbx", "StaticMesh"),
    ("Range/SM_Plate.fbx", "StaticMesh"),
    ("RifleRig/SK_R01.fbx", "SkeletalMesh"),
)


def plan(root):
    tasks = []
    for name, expected in INPUTS:
        source = root / "Artifacts" / name
        with source.open("rb") as file:
            if file.read(23) != b"Kaydara FBX Binary  \x00\x1a\x00":
                raise ValueError(f"Invalid FBX header: {name}")
            file.seek(0)
            digest = hashlib.sha256(file.read()).hexdigest()[:16]
        destination = f"/Game/Technical/P1/{source.stem}_{digest}"
        tasks.append((source, destination, expected))
    return tasks


def execute(tasks):
    import unreal
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    for source, destination, expected in tasks:
        existing = registry.get_assets_by_path(destination, recursive=True)
        if existing:
            if any(str(asset.asset_class_path.asset_name) == expected for asset in existing):
                unreal.log(f"Already imported: {destination}")
                continue
            raise RuntimeError(f"Partial import, inspect before retry: {destination}")
        task = unreal.AssetImportTask()
        for prop, value in dict(filename=str(source), destination_path=destination,
                                automated=True, save=True, replace_existing=False).items():
            task.set_editor_property(prop, value)
        tools.import_asset_tasks([task])
        paths = task.get_editor_property("imported_object_paths")
        assets = [unreal.load_asset(path) for path in paths]
        if not any(obj and obj.get_class().get_name() == expected for obj in assets):
            raise RuntimeError(f"Missing {expected} from {source.name}: {list(paths)}")
        unreal.log(f"{source.name}: {list(paths)}")


if __name__ == "__main__":
    batch = plan(ROOT)
    if "--check" in sys.argv:
        for path, target, kind in batch:
            print(path.name, target, kind)
    else:
        execute(batch)
