"""Blender batch audit of P1 FBX files. No scene changes are saved."""
import argparse
import math
from pathlib import Path
import sys

import bmesh
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Tools"))
from ImportP1 import sources


def convex(mesh):
    """Closed manifold + every face is a supporting plane, independent of winding."""
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.normal_update()
        if (not bm.faces or any(not e.is_manifold for e in bm.edges)
                or abs(bm.calc_volume()) < 1e-15):
            return False
        if len(bm.verts) > 512:
            return None
        tolerance = max(mesh.vertices[0].co.length * 1e-7, 1e-6)
        for face in bm.faces:
            if face.normal.length < .99:
                return False
            distances = [face.normal.dot(v.co - face.verts[0].co) for v in bm.verts]
            if min(distances) < -tolerance and max(distances) > tolerance:
                return False
        return True
    finally:
        bm.free()


def weight_info(objects, warnings):
    low, high, influences, missing = math.inf, 0, 0, 0
    for obj in objects:
        arm = obj.find_armature()
        if arm is None:
            missing += len(obj.data.vertices)
            continue
        bones = {b.name for b in arm.data.bones if b.use_deform}
        ids = {g.index for g in obj.vertex_groups if g.name in bones}
        for vertex in obj.data.vertices:
            weights = [g.weight for g in vertex.groups if g.group in ids and g.weight > 0]
            if not weights:
                missing += 1
                continue
            total = sum(weights)
            low, high = min(low, total), max(high, total)
            influences = max(influences, len(weights))
    if missing:
        warnings.append(f"без весов {missing}")
    if influences == 0:
        return "—"
    if low < .999 or high > 1.001:
        warnings.append("сумма весов")
    if influences > 8:
        warnings.append("более 8 влияний")
    return f"{low:.4f}–{high:.4f} / {influences}"


def totals(objects):
    return (sum(len(o.data.vertices) for o in objects),
            sum(len(p.vertices)-2 for o in objects for p in o.data.polygons))


def audit(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result = bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False, use_image_search=False)
    if "FINISHED" not in result:
        raise ValueError("FBX import cancelled")
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    geometry = [o for o in meshes if not o.name.upper().startswith("UCX_")]
    hulls = [o for o in meshes if o.name.upper().startswith("UCX_")]
    if not geometry:
        raise ValueError("No render mesh")
    warnings = []
    verts, tris = totals(geometry)
    hv, ht = totals(hulls)
    skeletal = path.stem.startswith("SK_")
    bones = sum(len(o.data.bones) for o in scene.objects if o.type == "ARMATURE")
    weights = weight_info(geometry, warnings) if skeletal else "—"
    if skeletal and not bones:
        warnings.append("нет скелета")
    if not hulls and not (skeletal or path.parent.name == "Knives" or path.stem.endswith("_LOD1")):
        warnings.append("нет UCX")
    for obj in hulls:
        check = convex(obj.data)
        if check is not True:
            reason = "пропуск >512 вершин" if check is None else "проверить форму"
            warnings.append(f"{obj.name} {reason}")
    uv_counts = [len(o.data.uv_layers) for o in geometry]
    if not min(uv_counts):
        warnings.append("нет UV")
    mats = {m.name for o in geometry for m in o.data.materials if m}
    if any(not any(o.data.materials) for o in geometry):
        warnings.append("нет материала")
    if len(mats) > 8:
        warnings.append("много материалов")
    if tris > (100000 if skeletal else 50000):
        warnings.append("проверить бюджет")
    return [len(geometry), verts, tris, len(hulls), hv, ht, bones, weights, len(mats),
            f"{min(uv_counts)}–{max(uv_counts)}", ", ".join(warnings) or "—"]


def main():
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("Run in background with factory startup")
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=Path, help="Artifacts directory for a small smoke run")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    artifacts = (args.sample or ROOT / "Artifacts").resolve()
    report = ROOT / ("Artifacts/MeshAudit.sample.md" if args.sample else "Docs/MeshAudit.md")
    names = ("Range/SM_Plate.fbx", "RifleRig/SK_R01.fbx") if args.sample else sources("all")
    files = {}
    for item in names:
        path = artifacts / item
        if path.suffix == ".fbx":
            files[path] = None
            if not path.stem.endswith("_LOD1"):
                lod = path.with_stem(path.stem + "_LOD1")
                if lod.is_file():
                    files[lod] = None
    lines = [
        "# Аудит сеток FBX", "",
        f"Blender {bpy.app.version_string}. Геометрия после импорта без анимаций. "
        "Вершины и треугольники UCX исключены из видимых сеток. "
        "Материалы считаются по уникальным именам, UV — диапазон числа каналов по сеткам. "
        "Веса — минимум и максимум суммы на взвешенную вершину и максимум влияний.", "",
        "| FBX | Сетки | Вершины | Треуг. | UCX | Верш. UCX | Треуг. UCX | Кости | Веса / влияния | Мат. | UV | Проверить |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---|---|",
    ]
    failures = []
    for path in files:
        key = path.relative_to(artifacts).as_posix()
        try:
            if not path.is_file():
                raise FileNotFoundError(key)
            row = audit(path)
        except Exception as exc:
            failures.append(key)
            row = ["—"] * 10 + [type(exc).__name__]
            print(key, exc)
        lines.append("| " + " | ".join(map(str, [key, *row])) + " |")
    lines.extend(["", "Порог для ручной проверки на файл — более 50 000 статических или 100 000 скелетных "
                  "треугольников, более 8 материалов или 8 влияний на вершину. Это ориентиры для профилирования. "
                  "UCX ожидается у статического окружения LOD0. Для оружия, персонажей и отдельных LOD1 проверка "
                  "наличия UCX отключена. Проверяются замкнутость рёбер, объём и расположение вершин относительно "
                  "плоскостей граней. Проверка не доказывает корректность физики UE или качество UV.", "",
                  "Повторить из корня проекта", "",
                  "    blender -b -t 2 --factory-startup --python-exit-code 1 --python Tools/AuditMeshes.py"])
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("FBX", len(files), "errors", len(failures))
    if failures:
        raise RuntimeError(", ".join(failures))


if __name__ == "__main__":
    main()
