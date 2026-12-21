import csv
import io
import json
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image
from check import audit, inspect, main, technical, PLACEMENTS, LIMIT


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)

    def make(self, name="blue.png", dims=(1080, 1350), **options):
        p = self.path / name
        Image.new("RGB", dims, "blue").save(p, **options)
        return p

    def run_cli(self, *args):
        stream = io.StringIO()
        with redirect_stderr(io.StringIO()), redirect_stdout(stream):
            code = main([str(self.path), *args])
        return code, stream.getvalue()

    def test_feed_boundaries(self):
        self.assertFalse(technical("facebook-feed", 600, 750, LIMIT))
        self.assertEqual(len(technical("facebook-feed", 596, 745, LIMIT + 1)), 3)
        for w in (800, 1910):
            self.assertFalse(technical("instagram-feed", w, 1000, 20))
        for w in (799, 1911):
            self.assertTrue(technical("instagram-feed", w, 1000, 20))

    def test_vertical(self):
        self.assertTrue(technical("facebook-reels", 700, 599, 1))
        self.assertFalse(technical("instagram-reels", 500, 599, 1))
        self.assertTrue(technical("instagram-stories", 499, 599, 1))

    def test_canvas_is_advice(self):
        rows = list(audit([self.make()], PLACEMENTS))
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(x["check"] == "PASS" and not x["matches_canvas"] for x in rows))

    def test_rotation(self):
        exif = Image.Exif()
        exif[274] = 6
        info = inspect(self.make("rotated.JPG", (800, 600), exif=exif))
        self.assertEqual((info["width"], info["height"]), (600, 800))

    def test_renamed(self):
        row = next(audit([self.make("wrong.jpg", format="PNG")], PLACEMENTS))
        self.assertEqual((row["format"], row["check"]), ("PNG", "REVIEW"))

    def test_animation(self):
        p = self.make(save_all=True, append_images=[Image.new("RGB", (1080, 1350), "red")])
        self.assertEqual(next(audit([p], PLACEMENTS))["check"], "REVIEW")

    def test_damage_and_recovery(self):
        (self.path / "a.png").write_bytes(b"not an image")
        self.make()
        code, data = self.run_cli("--json", "-p", "facebook-feed")
        self.assertEqual(code, 1)
        self.assertEqual([r["check"] for r in json.loads(data)], ["REVIEW", "PASS"])

    def test_duplicate_csv(self):
        a = self.make("=sum(3).png")
        (self.path / "same.png").write_bytes(a.read_bytes())
        code, text = self.run_cli("-p", "instagram-stories", "-p", "instagram-stories")
        self.assertEqual(code, 0)
        first, copy = csv.DictReader(io.StringIO(text))
        self.assertEqual(first["file"], "'=sum(3).png")
        self.assertEqual(copy["same_bytes_as"], first["file"])

    def test_oversize(self):
        p = self.path / "over.jpg"
        with p.open("wb") as f:
            f.truncate(LIMIT + 1)
        self.assertEqual(inspect(p)["check"], "FAIL")

    def test_empty(self):
        with self.assertRaises(SystemExit) as context:
            self.run_cli()
        self.assertEqual(context.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
