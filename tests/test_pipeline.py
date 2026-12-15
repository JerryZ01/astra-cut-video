import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from audit import inspect
from bed import extend
from demo import example
from inspect_plan import render
from project import load, sample, srt


class Plans(unittest.TestCase):
    def check_plan(self, plan):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.json"
            path.write_text(json.dumps(plan), encoding="utf8")
            return load(path, check_media=False)

    def test_examples_and_paper_edits(self):
        for key, frames, shots in [
            ("wenjun", 1568, 27),
            ("liangnan", 1568, 34),
            ("guchen", 2316, 54),
        ]:
            p = load(ROOT / f"examples/{key}.json", check_media=False)
            self.assertEqual((p["frames"], len(p["video"])), (frames, shots))
            doc = (ROOT / f"docs/{key}.md").read_text(encoding="utf8")
            self.assertEqual(doc.strip(), "\n".join(render(p)).strip())

    def test_sample_exact(self):
        self.assertEqual(sample(2316, 25), 4446720)

    def test_subtitles_exclude_quotes(self):
        t = srt(example())
        self.assertIn("00:00:00,080 --> 00:00:02,320", t)
        self.assertNotIn("先见听者", t)

    def test_bad_plans(self):
        valid = example()
        self.check_plan(valid)
        for field, key, value in [
            ("video", "end", 49),
            ("video", "in_frame", -1),
            ("audio", "role", "原剧配乐"),
            ("audio", "fade_in", -0.1),
        ]:
            p = copy.deepcopy(valid)
            p[field][0][key] = value
            with self.assertRaises(ValueError):
                self.check_plan(p)
        p = example()
        p["sources"]["a"]["file"] = "../private.mp4"
        with self.assertRaises(ValueError):
            self.check_plan(p)
        p = example()
        p["quotes"][0][1] = 151
        with self.assertRaises(ValueError):
            self.check_plan(p)
        p = example()
        p["music_curve"] = [[10, 0], [9, -1]]
        with self.assertRaises(ValueError):
            self.check_plan(p)


class Sound(unittest.TestCase):
    def test_phase_aligned_loop(self):
        x = np.sin(np.arange(220) * np.pi / 50)[:, None]
        z = extend(x, 550, 0, 100, 20)
        np.testing.assert_allclose(
            z[:, 0], np.sin(np.arange(550) * np.pi / 50), atol=1e-6
        )
        with self.assertRaises(ValueError):
            extend(x, 550, 0, 210, 20)

    def test_gap_and_tail_independent(self):
        x = np.ones((8000, 2)) * 0.1
        self.assertFalse(inspect(x, 1000)["events"])
        x[2000:3000] = 0
        names = {a[0] for a in inspect(x, 1000)["events"]}
        self.assertIn("gap", names)
        self.assertNotIn("tail", names)
        x[-2000:] *= 0.01
        self.assertIn("tail", {a[0] for a in inspect(x, 1000)["events"]})

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            inspect(np.array([np.nan]))


if __name__ == "__main__":
    unittest.main()
