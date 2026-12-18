# Text & sprite animation companion

An independent local Python CLI; OpenToonz remains unchanged. It turns a versioned JSON scene and local PNG sprites into a transparent PNG sequence, optional per-layer PNG sequences, and a small looping GIF. Rendering never calls a model. An optional OpenAI-compatible chat-completions client creates or revises the JSON from plain text. Text-only mode chooses from the supplied local catalog; it does not draw new character art.

## Quick start (Python 3.10+)

Install Pillow into your Python environment, then render the sample from this directory. Use `python3` below on platforms where `python` is unavailable.

```sh
python -m pip install -r requirements.txt
python sprite_animation.py demo --out sample
python sprite_animation.py list-assets --assets sample/assets
python sprite_animation.py validate --scene sample/scene.json --assets sample/assets
python sprite_animation.py render --scene sample/scene.json --assets sample/assets --out sample-render --layers
python -m unittest -v test_sprite_animation
```

Open `sample-render/preview.gif`. The two-second sample contains two tosses of a synthetic coin, with the second higher. For your own art, place static PNGs in a new asset directory; the filename without `.png` is its asset ID. Parent folders, SVGs, animations, and image links are not traversed. Use fresh output names: the CLI does not replace an existing scene or render directory.

## Animate with a text prompt

Point to a local OpenAI-compatible server (example below), or provide the HTTPS base URL and model identifier of your provider. If the provider needs a key, set `OPENAI_API_KEY` in your shell; use only the key for that exact endpoint, and unset this variable for a local server that does not require auth. Do not put keys in the scene or send them in chat.

```sh
python sprite_animation.py plan --assets sample/assets --base-url http://127.0.0.1:8000/v1 --model YOUR_MODEL --prompt "Монетка подлетает над ладонью дважды. Второй подброс выше. Зациклить." --out coin.json
python sprite_animation.py render --scene coin.json --assets sample/assets --out coin-render --layers
python sprite_animation.py revise --scene coin.json --assets sample/assets --base-url http://127.0.0.1:8000/v1 --model YOUR_MODEL --prompt "Сделай второй подброс ниже. Первый оставь как есть." --out coin-v2.json
```

A request sends the text plus local sprite IDs and dimensions, not PNG bytes. A revision also sends the input plan. With a remote provider, this data leaves the machine. Accept only valid JSON with known sprite IDs; we do not execute scripts, allow redirects, or retry automatically. The provider can return an invalid plan or unwanted motion: inspect the preview before exporting. You can hand-edit `scene.json` without any model.

## ScenePlan v1

Example (frame 48 is the matching terminal key, not another exported frame):

```json
{
  "version": 1, "width": 320, "height": 180, "fps": 24, "frames": 48,
  "layers": [
    {
      "id": "coin", "asset": "coin",
      "keys": [
        {"frame": 0, "x": 156, "y": 126, "ease": "smooth"},
        {"frame": 24, "x": 156, "y": 72, "rotation": 180, "ease": "smooth"},
        {"frame": 48, "x": 156, "y": 126, "rotation": 360}
      ]
    }
  ]
}
```

- Layers composite from back to front in array order. Position is the centre of the sprite, in canvas pixels starting at the top left. Positive rotation is clockwise, in degrees. Scale and opacity default to 1; position defaults to centre of canvas. Omitted values carry forward from the last key.
- Each layer starts at frame 0, keyframes increase, and `ease` applies to the outgoing segment (`linear`, `smooth`, `hold`). A constant layer needs one key. To close a loop, match start/end transforms at frame count; rendering emits [0, frames), with file numbering from 1.
- Bounds: 1–240 generated frames, 1–60 fps, canvas up to 2048 × 2048, at most 12 layers and a bounded total pixel budget. Whole sprites transform rigidly; multipart artwork needs multiple PNGs. No geometry rigging, sprite generation, camera or native editable key authoring in this version.

## Bring it into OpenToonz

See the [optional script importer and stock CLI checks](native/README.md) for a layered handoff and native verification limits.

- `frames/frame.0001.png`… is the composited sequence. `--layers` also emits full-canvas `layers/<id>/<id>.0001.png`… for each layer, bottom to top in `manifest.json`. This opens the option of keeping layers separate in OpenToonz; transforms are already baked into images, not magically turned back into native keys.
- Match the project resolution and FPS to `manifest.json`. Load each sequence as a level, expose from row 1 and keep layer order. The GIF is a low-resolution preview with binary transparency; use PNG for final alpha and resolution.
- A future local MCP server can wrap the same operations: `list_assets`, `validate_scene`, `create_scene` / `revise_scene`, `render_preview`, `export_scene`. Prefer one local process or stdio, constrain workspace and filenames, and let the existing MCP client's model build the JSON instead of sending a second inference by default.
