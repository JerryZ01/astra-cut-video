import json
from pathlib import Path
import sys
import unittest

from imageio_ffmpeg import read_frames

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from gallery import check_chapters, generate
from inspect_plan import read_plan


class Gallery(unittest.TestCase):
    def test_generated_files(self):
        for file, expected in generate():
            self.assertEqual((ROOT / file).read_text(encoding="utf8"), expected, file)

    def test_chapters_begin_on_unique_ordered_shots(self):
        for seq in ([], [2], [1, 1], [1, 3, 2], [1, 5], [1, 1.5]):
            with self.assertRaises(ValueError):
                check_chapters([[i, "name", "hint"] for i in seq], 4)

    def test_web_copies(self):
        entries = json.loads((ROOT / "catalog.json").read_text(encoding="utf8"))
        for entry in entries:
            key = entry["id"]
            with self.subTest(film=key):
                plan = read_plan(ROOT / f"examples/{key}.json")
                path = ROOT / f"docs/media/{key}.mp4"
                with path.open("rb") as f:
                    header = f.read(1024 * 1024)
                self.assertGreater(header.find(b"moov"), 0)
                self.assertLess(header.find(b"moov"), header.find(b"mdat"))
                stream = read_frames(str(path))
                try:
                    meta = next(stream)
                    self.assertEqual(meta["codec"], "h264")
                    self.assertEqual(meta["audio_codec"], "aac")
                    self.assertEqual(meta["fps"], plan["fps"])
                    self.assertAlmostEqual(meta["duration"], plan["frames"]/plan["fps"], delta=.05)
                finally:
                    stream.close()

    def test_guchen_is_remixed_version(self):
        p = read_plan(ROOT / "examples/guchen.json")
        self.assertEqual(p["mix_notes"]["joins_seconds"], [30, 62])
        self.assertNotIn("music_curve", p)
        self.assertFalse(any(a["role"] == "环境" for a in p["audio"]))
