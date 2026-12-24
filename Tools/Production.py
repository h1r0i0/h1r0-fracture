"""Aurora production CLI. Cache only complete, successful local builds."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = Path(__file__).with_suffix(".json")
AURORA = "Artifacts/Knives/Aurora.blend"
FRAMES = [f"Artifacts/Frames/Aurora/{i:03}.jpeg" for i in range(1, 73, 3)]
# Script, source blend, additional dependencies, outputs, script arguments
STAGES = {
    "topology": ("../Tests/GripTopology.py", "Artifacts/Hands/Viewmodel.blend", ["Tools/KnifeGrip.py"],
                 ["Reports/GripTopology.json"], []),
    "seam": ("../Tests/GripSeam.py", AURORA, [], ["Reports/GripSeam.json"], []),
    "compare": ("CompareGrip.py", None, ["Docs/AuroraBefore.jpeg","Docs/Aurora37.jpeg"],
                ["Docs/AuroraCompare.jpeg"], []),
    "asset": ("Knives.py", "Artifacts/Hands/Viewmodel.blend", ["Tools/KnifeGrip.py"],
              [AURORA, "Artifacts/Knives/SM_Aurora.fbx", "Docs/Aurora1.jpeg", "Docs/Aurora37.jpeg"], ["--", "0"]),
    "reverse": ("GripReverse.py", AURORA, [],
                ["Docs/AuroraReverse.jpeg", "Docs/AuroraClose.jpeg"], []),
    "motion": ("InspectMotion.py", AURORA, [], ["Artifacts/Frames/Aurora/Inspect.blend", *FRAMES], []),
    "qa": ("GripQA.py", AURORA, [], ["Reports/Grip.json"], []),
    "sheet": ("AuroraSheet.py", None, FRAMES, ["Docs/AuroraSheet.jpeg", "Docs/Aurora.webp"], []),
}
DEPENDENCIES = {"topology": [], "asset": ["topology"], "seam": ["asset"], "compare": ["asset"], "reverse": ["asset"], "motion": ["asset"],
                "qa": ["asset","seam"], "sheet": ["qa","compare","reverse","motion"]}


def digest(path):
    h = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def signatures(paths):
    return {str(p): digest(p) if p.is_file() and p.stat().st_size else None for p in paths}


def stage(record, inputs, outputs, recipe, command, plan=False, force=False):
    before = signatures(inputs)
    recipe = {"settings": recipe, "inputs": before}
    current = signatures(outputs)
    if not force and all(before.values()) and all(current.values()) and record.is_file():
        if json.loads(record.read_text(encoding="utf-8")) == dict(recipe, outputs=current):
            return "cached"
    if plan:
        return "pending"
    if not all(before.values()):
        raise FileNotFoundError([k for k, v in before.items() if not v])
    # A failed process must never leave a reusable cache record.
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text("{}", encoding="utf-8")
    old = {p: p.stat().st_mtime_ns if p.is_file() else None for p in outputs}
    command()
    after = signatures(outputs)
    stale = [str(p) for p in outputs if not after[str(p)] or p.stat().st_mtime_ns == old[p]]
    if stale or signatures(inputs) != before:
        raise RuntimeError(f"Missing/stale outputs or changed inputs: {stale}")
    tmp = record.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(recipe, outputs=after), indent=2), encoding="utf-8")
    tmp.replace(record)
    return "built"


def self_test():
    with tempfile.TemporaryDirectory() as base:
        src, dst, record = [Path(base)/p for p in ("input", "output", "cache.json")]
        src.write_bytes(b"initial")
        def build():
            dst.write_bytes(src.read_bytes())
        def check(fn=build, **opts):
            return stage(record, [src], [dst], "test", fn, **opts)
        assert check(plan=True) == "pending" and not record.exists()
        assert check() == "built" and check() == "cached"
        src.write_bytes(b"changed")
        assert check(plan=True) == "pending"
        dst.unlink()
        assert check() == "built"
        dst.write_bytes(b"edited")
        assert check(plan=True) == "pending"
        try:
            check(lambda: None)
        except RuntimeError:
            assert json.loads(record.read_text()) == {}
        else:
            raise AssertionError("Stale output accepted")
        dst.unlink()
        assert check() == "built" and check(force=True, plan=True) == "pending"
    print("PASS cache in temporary directory")


def main():
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
    parser = argparse.ArgumentParser()
    parser.add_argument("--module", choices=list(cfg["modules"]))
    parser.add_argument("--blender", type=Path, default=Path(cfg["blender"]))
    for flag in ("list", "plan", "force", "self-test"):
        parser.add_argument("--"+flag, action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.list:
        for name, target in cfg["modules"].items():
            print(name, target or "unavailable")
        return
    target = cfg["modules"].get(args.module, "sheet")
    if not target or cfg["asset"] != "Aurora":
        parser.error("Unavailable module or asset")
    blender = (ROOT/args.blender).resolve()
    cache = ROOT/".local/Production/Aurora"
    env = dict(os.environ, BLENDER_USER_RESOURCES=str(cache/"resources"), PYTHONDONTWRITEBYTECODE="1")
    done = {}
    def run(key):
        if key in done:
            return
        for previous in DEPENDENCIES[key]:
            run(previous)
        script, scene, extra, results, flags = STAGES[key]
        tool = ROOT/"Tools"/script
        inputs = [tool, CONFIG, Path(__file__).resolve(), *(ROOT/p for p in extra)]
        if scene:
            inputs.extend((blender, ROOT/scene))
            cmd = [str(blender), "-b", str(ROOT/scene), "-t", str(cfg["threads"]),
                   "--python-exit-code", "1", "--python", str(tool), *flags]
            runtime = "blender"
        else:
            cmd = [sys.executable, str(tool)]
            runtime = sys.version + version("Pillow")
        print("stage", key, flush=True)
        dirty = args.plan and any(done[d] != "cached" for d in DEPENDENCIES[key])
        done[key] = stage(cache/(key+".json"), inputs, [ROOT/p for p in results], [cmd, runtime],
                          lambda: subprocess.run(cmd, cwd=ROOT, env=env, check=True),
                          args.plan, args.force or dirty)
        print(key, done[key], flush=True)
    run(target)


if __name__ == "__main__":
    main()
