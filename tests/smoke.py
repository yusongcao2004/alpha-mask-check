"""Exercise the public command line against the miniature mug fixture."""

import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tempfile
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "fixtures"
REFERENCE = FIXTURES / "reference.png"


class CompareSmoke(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)

    def compare(self, cutout, *options, status=0, source=FIXTURES / "source.png"):
        result = subprocess.run(
            [sys.executable, "-B", ROOT / "compare.py", source, cutout, *options],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, status, result.stderr or result.stdout)
        if status == 2:
            return result.stderr
        return json.loads(result.stdout)

    def test_readme_examples_have_input_files(self):
        for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("python3 compare.py "):
                source, cutout = shlex.split(line)[2:4]
                for name in (source, cutout):
                    self.assertTrue((ROOT / name).is_file(), name)

    def test_examples_and_edge_preview(self):
        expected = json.loads((ROOT / "expected.json").read_text(encoding="utf-8"))
        options = ("--reference", REFERENCE, "--check-corners")
        self.assertEqual(self.compare(FIXTURES / "good.png", *options), expected["good"])
        preview = self.work / "edge.png"
        report = self.compare(FIXTURES / "clipped.png", *options, "--preview", preview,
                              "--crop", "31", "7", "44", "24", status=1)
        self.assertEqual(report, expected["clipped"])
        with Image.open(preview) as actual, Image.open(ROOT / "edge-preview.png") as saved:
            self.assertEqual((actual.size, actual.mode), (saved.size, saved.mode))
            self.assertEqual(actual.tobytes(), saved.tobytes(), "edge preview pixels differ")

    def test_clipped_without_reference(self):
        report = self.compare(FIXTURES / "clipped.png")
        self.assertIsNone(report["alpha_vs_reference"])
        self.assertIsNone(report["nontransparent_corners"])
        self.assertEqual(report["changed_rgb_pixels"], 0)

    @unittest.skipUnless(hasattr(signal, "SIGXFSZ"), "requires a file size limit")
    def test_interrupted_preview_can_be_retried(self):
        import resource

        def limit_output_size():
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE, (16, 16))

        preview = self.work / "preview.png"
        cutout = FIXTURES / "good.png"
        options = ("--preview", preview, "--crop", "0", "0", "4", "4")
        result = subprocess.run(
            [sys.executable, "-B", ROOT / "compare.py", FIXTURES / "source.png",
             cutout, *options], preexec_fn=limit_output_size, capture_output=True,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertFalse(preview.exists())
        self.compare(cutout, *options)
        self.assertTrue(preview.is_file())

    def test_closed_report_pipe(self):
        read_fd, write_fd = os.pipe()
        os.close(read_fd)
        with os.fdopen(write_fd, "wb") as pipe:
            result = subprocess.run(
                [sys.executable, "-B", ROOT / "compare.py", FIXTURES / "source.png",
                 FIXTURES / "good.png"], stdout=pipe, stderr=subprocess.PIPE,
            )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn(b"Exception ignored", result.stderr)

    @unittest.skipUnless(os.name == "posix", "requires POSIX file descriptors")
    def test_closed_stdout_descriptor(self):
        result = subprocess.run(
            [sys.executable, "-B", ROOT / "compare.py", FIXTURES / "source.png",
             FIXTURES / "good.png"], preexec_fn=lambda: os.close(1), stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_hidden_and_partial_rgb(self):
        path = self.work / "edited.png"
        with Image.open(FIXTURES / "good.png") as image:
            image.putpixel((0, 0), (0, 0, 0, 0))
            image.save(path)
            self.assertEqual(self.compare(path, "--reference", REFERENCE)["changed_rgb_pixels"], 0)
            alpha = image.getpixel((39, 12))[3]
            self.assertTrue(0 < alpha < 255, "expected a partially covered handle pixel")
            image.putpixel((39, 12), (0, 0, 0, alpha))
            image.save(path)
        report = self.compare(path, "--reference", REFERENCE, status=1)
        self.assertEqual(report["changed_rgb_pixels"], 1)
        self.assertEqual(report["alpha_vs_reference"], {"lower_pixels": 0, "higher_pixels": 0})

    def test_preview_fits_reader_limit(self):
        preview = self.work / "large.png"
        # Lower the reader limit so this check only needs a six-pixel-wide crop.
        entry = ("from PIL import Image\nImage.MAX_IMAGE_PIXELS = 2000\n"
                 "from compare import main\nraise SystemExit(main())")
        result = subprocess.run(
            [sys.executable, "-B", "-c", entry, FIXTURES / "source.png", FIXTURES / "good.png",
             "--preview", preview, "--crop", "0", "0", "6", "6"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("smaller crop", result.stderr)
        self.assertFalse(preview.exists())

    def test_preview_uses_original_rgb_without_reference(self):
        source = self.work / "source with color key.png"
        with Image.open(FIXTURES / "source.png") as original:
            original.save(source, transparency=(255, 255, 255))
        preview = self.work / "edge.png"
        self.compare(FIXTURES / "good.png", "--preview", preview,
                     "--crop", "0", "0", "1", "1", source=source)
        with Image.open(preview) as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 255, 255))
            self.assertEqual(image.getpixel((16, 0)), (68, 68, 68))

    def test_corner_rule_is_optional(self):
        path = self.work / "corner.png"
        with Image.open(FIXTURES / "good.png") as image:
            image.putpixel((0, 0), (255, 255, 255, 1))
            image.save(path)
        self.assertIsNone(self.compare(path)["nontransparent_corners"])
        self.assertEqual(self.compare(path, "--check-corners", status=1)["nontransparent_corners"], 1)
        report = self.compare(path, "--reference", REFERENCE, status=1)
        self.assertEqual(report["alpha_vs_reference"], {"lower_pixels": 0, "higher_pixels": 1})

    def test_damaged_png_is_an_input_error(self):
        data = (FIXTURES / "good.png").read_bytes()
        bad_checksum = bytearray(data)
        bad_checksum[-13] ^= 1  # Last byte of the image data checksum, before IEND.
        path = self.work / "damaged.png"
        for label, damaged in (("missing end", data[:-12]), ("partial end", data[:-1]),
                               ("bad checksum", bad_checksum)):
            with self.subTest(label=label):
                path.write_bytes(damaged)
                self.assertNotIn("Traceback", self.compare(path, status=2))

    def test_different_sizes(self):
        path = self.work / "small.png"
        Image.new("RGBA", (1, 1)).save(path)
        self.assertIn("dimensions", self.compare(path, status=2))


if __name__ == "__main__":
    unittest.main()
