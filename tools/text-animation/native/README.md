# OpenToonz handoff (experimental)

The companion renders transparent PNG files. You can import the combined PNG sequence through **File → Load Level** without scripts. For independently replaceable or compositable layers, render with `--layers` and import one sequence per layer. These are rendered frames, **not native editable position/rotation keyframes**. Keep the companion's `ScenePlan` as the editable source of motion.

## Why this is not just a call to tcomposer

Stock OpenToonz 1.8.0, according to its source:

- [tcomposer](https://github.com/opentoonz/opentoonz/blob/v1.8.0/toonz/sources/tcomposer/tcomposer.cpp#L599-L655) renders an existing scene.
- [tcleanup](https://github.com/opentoonz/opentoonz/blob/v1.8.0/toonz/sources/tcleanupper/tcleanupper.cpp#L489-L561) cleans drawings in an existing scene; [tconverter](https://github.com/opentoonz/opentoonz/blob/v1.8.0/toonz/sources/tconverter/tconverter.cpp#L457-L478) converts files/levels.
- [The OpenToonz executable's positional `.toonzscript` mode](https://github.com/opentoonz/opentoonz/blob/v1.8.0/toonz/sources/toonz/main.cpp#L677-L711) can load levels, expose their frames in columns and save a scene via the [public Scene binding](https://github.com/opentoonz/opentoonz/blob/v1.8.0/toonz/sources/include/toonz/scriptbinding_scene.h). Its public Scene interface does not expose stage transform keys or scene camera/FPS setters. This mode still initializes Qt and an OpenToonz project; it isn't a proven cross-platform headless authoring API. The launcher can return exit code 1 after evaluation, so exit status alone is not evidence that a scene was or was not saved.

## Prepare a script for an existing project

From the repository root, substituting your actual paths and layer IDs:

```powershell
py -3 tools/text-animation/native/prepare_import.py --render .\out --scenes "C:\Animation\Demo\scenes" --name lucky-preview --layer hand --layer coin
```

Omit both `--layer` flags for the combined sequence. Ordered layer flags go back to front. The rendered assets are linked, not embedded, so keep the render folder in place. If needed, pass a trusted, empty `.tnz` with the desired canvas and FPS via `--template`; otherwise the script creates a scene with project defaults. Check timing, backdrop and the camera after opening the scene.

The command prepares a new `.toonzscript` in the scenes folder. You can try it from OpenToonz's script console or pass the installed OpenToonz executable with `--opentoonz`. The latter runs through the positional script path and checks that a nonempty `.tnz` appears, not that it reopens or renders correctly. Use a disposable project for the first run. If it doesn't start or recognize a sequence, use **File → Load Level** to import the PNG files instead.

**Verification scope:** generator and host-call behavior tested against a stub; the installed native OpenToonz executable is not present on the test computer. Native file creation, camera sizing and render round-trip remain Windows smoke checks. No change to OpenToonz engine code was needed for the companion.
