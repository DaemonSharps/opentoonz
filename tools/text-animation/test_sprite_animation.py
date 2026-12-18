import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

import sprite_animation as app


class InMemoryTest(unittest.TestCase):
    def setUp(self):
        self.images = app.demo_assets()
        self.assets = {k: (None, v.size) for k, v in self.images.items()}
        self.raw = app.demo_scene()
        self.plan = app.validate(self.raw, self.assets)

    def test_toss_and_loop(self):
        keys = self.plan["layers"][1]["keys"]
        self.assertEqual(app.pose(keys, 0)["y"], 126)
        self.assertEqual(app.pose(keys, 11)["y"], 81)
        self.assertEqual(app.pose(keys, 18)["y"], 126)
        self.assertEqual(app.pose(keys, 33)["y"], 54)
        self.assertEqual(app.pose(keys, 42)["y"], 126)
        first = app.render_frame(self.plan, self.images, 0)
        end = app.render_frame(self.plan, self.images, 48)
        self.assertEqual(app.encode_png(first), app.encode_png(end))
        self.assertEqual(first.getpixel((0, 0)), (0, 0, 0, 0))
        self.assertNotEqual(app.encode_png(first), app.encode_png(app.render_frame(self.plan, self.images, 33)))

    def test_preview_codec(self):
        frames = [app.render_frame(self.plan, self.images, i) for i in range(48)]
        with Image.open(io.BytesIO(app.encode_gif(frames,24))) as gif:
            self.assertEqual(gif.size, (320,180))
            self.assertEqual(gif.info["loop"], 0)
            self.assertGreater(gif.n_frames, 3)
            self.assertEqual(gif.convert("RGBA").getpixel((0,0))[3], 0)
            durations = []
            for i in range(gif.n_frames):
                gif.seek(i)
                durations.append(gif.info["duration"])
            self.assertEqual(sum(durations), 2000)

    def test_rejects_bad_scene(self):
        with self.assertRaisesRegex(ValueError, "asset ID"):
            self.raw["layers"][0]["asset"] = "../secret"
            app.validate(self.raw,self.assets)
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            app.decode(b'{"x":0,"x":1}')
        raw = app.demo_scene()
        raw["layers"][1]["keys"][1]["x"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite"):
            app.validate(raw,self.assets)

    def test_model_contract_one_request_and_no_paths(self):
        calls = []
        def transport(req):
            calls.append(req)
            payload = json.loads(req.data)
            self.assertEqual(payload["model"],"mock")
            user = json.loads(payload["messages"][1]["content"])
            self.assertEqual(user["assets"],{"hand":[56,32],"coin":[24,24]})
            self.assertNotIn("current_scene",user)
            return json.dumps({"choices":[{"message":{"content":json.dumps(self.raw)}}]}).encode()
        model_plan = app.plan_with_model("Подбрось монету",self.assets,"http://127.0.0.1:8000/v1","mock",None,transport=transport)
        self.assertEqual(self.plan,model_plan)
        self.assertEqual([q.full_url for q in calls],["http://127.0.0.1:8000/v1/chat/completions"])
        with self.assertRaisesRegex(ValueError,"HTTPS"):
            app.plan_with_model("Тест",self.assets,"http://example.com/v1","mock",None,transport=transport)

    def test_revise_passes_current_scene_and_rejects_hallucinated_asset(self):
        def transport(req):
            payload = json.loads(req.data)
            self.assertEqual(json.loads(payload["messages"][1]["content"])["current_scene"],self.plan)
            bad = app.demo_scene()
            bad["layers"][1]["asset"] = "unknown"
            return json.dumps({"choices":[{"message":{"content":json.dumps(bad)}}]}).encode()
        with self.assertRaisesRegex(ValueError,"Unknown asset"):
            app.plan_with_model("Выше",self.assets,"http://localhost:8000/v1","mock",None,
                                current=self.plan,transport=transport)


class FilesystemTest(unittest.TestCase):
    def test_cli_writes_layers_and_refuses_existing(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            demo, out_a, out_b = [base / n for n in ("sample","a","b")]
            self.assertEqual(app.main(["demo","--out",str(demo)]),0)
            args = ["render","--scene",str(demo/"scene.json"),"--assets",str(demo/"assets"),"--layers","--out"]
            self.assertEqual(app.main(args+[str(out_a)]),0)
            self.assertEqual(app.main(args+[str(out_b)]),0)
            self.assertEqual(app.main(args+[str(out_a)]),2)
            self.assertEqual(len(list((out_a/"frames").glob("*.png"))),48)
            self.assertEqual(len(list((out_a/"layers"/"coin").glob("*.png"))),48)
            self.assertEqual(len(list((out_a/"layers"/"hand").glob("*.png"))),48)
            manifest = app.load_json(out_a/"manifest.json")
            self.assertEqual(manifest["frames"],48)
            fa = {p.relative_to(out_a):p.read_bytes() for p in out_a.rglob("*") if p.is_file()}
            fb = {p.relative_to(out_b):p.read_bytes() for p in out_b.rglob("*") if p.is_file()}
            self.assertEqual(fa,fb)
            with Image.open(out_a/"frames"/"frame.0001.png") as image:
                self.assertEqual(image.getpixel((0,0)),(0,0,0,0))


if __name__ == "__main__":
    unittest.main()
