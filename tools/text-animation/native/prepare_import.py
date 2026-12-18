#!/usr/bin/env python3
"""Prepare (optionally run) a trusted OpenToonz script for rendered PNG levels."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

STEM = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def name(value: str) -> str:
    if not STEM.fullmatch(value):
        raise ValueError(f"Invalid name: {value!r} (use ASCII letters, digits, _ or -)")
    return value


def sequence(folder: Path, stem: str) -> tuple[str, int]:
    stem = name(stem)
    files = sorted(folder.glob(f"{stem}.*.png"))
    if not files or len(files) > 9999 or any(
        p.name != f"{stem}.{i:04d}.png" or p.is_symlink() or not p.is_file()
        for i, p in enumerate(files, 1)
    ):
        raise ValueError(f"Expected contiguous {stem}.0001.png … in {folder}")
    return (folder / f"{stem}..png").resolve().as_posix(), len(files)


def prepare(render: Path, scenes: Path, scene_id: str, layer_ids: list[str], template: Path | None = None) -> tuple[Path, Path]:
    scene_id = name(scene_id)
    render, scenes = render.resolve(strict=True), scenes.resolve(strict=True)
    if not render.is_dir() or not scenes.is_dir():
        raise ValueError("The render and the existing OpenToonz project scenes directories are required")
    if len(set(layer_ids)) != len(layer_ids):
        raise ValueError("Layer IDs must be unique and ordered from back to front")
    levels = [(layer, *sequence(render / "layers" / name(layer), layer)) for layer in layer_ids]
    if not levels:
        levels = [("frame", *sequence(render / "frames", "frame"))]
    if len({length for _, _, length in levels}) != 1:
        raise ValueError("All levels must contain the same number of frames")
    if template is not None:
        template = template.resolve(strict=True)
        if template.suffix.lower() != ".tnz" or not template.is_file():
            raise ValueError("Template must be an existing empty OpenToonz .tnz scene")
    scene, script = scenes / f"{scene_id}.tnz", scenes / f"{scene_id}.toonzscript"
    if scene.exists() or scene.is_symlink():
        raise FileExistsError(scene)
    with script.open("x", encoding="utf-8", newline="\n") as output:
        output.write("// Generated locally from PNG filenames. No model-supplied code.\n")
        output.write(f"var output = {json.dumps(scene.as_posix())};\n")
        output.write(f"var levels = {json.dumps(levels)};\n")
        output.write(f"var template = {json.dumps(template.as_posix() if template else None)};\n")
        output.write('''if (new FilePath(output).exists) throw new Error("Output scene already exists");
var scene = template ? new Scene(template) : new Scene();
if (template && (scene.frameCount > 0 || scene.columnCount > 0)) {
  throw new Error("Template must be empty");
}
for (var col = 0; col < levels.length; col++) {
  var level = scene.loadLevel(levels[col][0], levels[col][1]);
  var ids = level.getFrameIds();
  if (ids.length !== levels[col][2]) throw new Error("Unexpected frame count: " + levels[col][0]);
  for (var row = 0; row < ids.length; row++) {
    if (Number(ids[row]) !== row + 1) throw new Error("Unexpected frame ID: " + ids[row]);
    scene.setCell(row, col, level, ids[row]);
  }
}
scene.save(output);
print("TEXT_ANIMATION_IMPORT_SAVED " + output);
''')
    return script, scene


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", type=Path, required=True)
    parser.add_argument("--scenes", type=Path, required=True, help="Existing OpenToonz project's scenes directory")
    parser.add_argument("--name", required=True, help="Name of the new scene, without extension")
    parser.add_argument("--layer", action="append", default=[], help="Repeat in back-to-front order; default is combined frames")
    parser.add_argument("--template", type=Path, help="Optional trusted empty scene with the desired FPS and canvas")
    parser.add_argument("--opentoonz", type=Path, help="Run a locally installed executable (experimental)")
    args = parser.parse_args()
    try:
        exe = args.opentoonz.resolve(strict=True) if args.opentoonz else None
        script, scene = prepare(args.render, args.scenes, args.name, args.layer, args.template)
        print(script, flush=True)
        if exe is not None:
            proc = subprocess.run([str(exe), str(script)], timeout=120, check=False)
            # In v1.8.0 the positional script path returns 1 even after evaluation.
            if scene.is_symlink() or not scene.is_file() or scene.stat().st_size == 0:
                raise RuntimeError(f"OpenToonz did not create a nonempty scene (exit {proc.returncode})")
            print(f"Scene file created: {scene}; open it in OpenToonz to verify the levels.")
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"OpenToonz import: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
