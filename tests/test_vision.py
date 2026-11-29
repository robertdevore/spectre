import base64
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "native"))
import vision
from support import fixture


class VisionTests(unittest.TestCase):
    def test_signatures_reject_malformed_and_unsupported_files(self):
        for bogus in (b"fake",b"RIFF\x22\0\0\0WEBP",b"%PDF-1.7"):
            with self.assertRaises(vision.InputError):
                vision.decode(bogus)

    def test_exif_is_applied_and_not_retained(self):
        image = Image.new("RGB",(100,50),"red")
        exif = Image.Exif()
        exif[274] = 6
        exif[315] = "remove this metadata"
        raw = BytesIO()
        image.save(raw,"JPEG",exif=exif)
        result = vision.analyze({"image":base64.b64encode(raw.getvalue())})
        self.assertEqual((result["width"],result["height"]),(50,100))
        with Image.open(BytesIO(base64.b64decode(result["preview"]))) as normalized:
            self.assertEqual(len(normalized.getexif()),0)

    def test_png_and_webp(self):
        for format in ("PNG","WEBP"):
            raw = BytesIO()
            Image.new("RGB",(55,55)).save(raw,format)
            self.assertEqual(vision.decode(raw.getvalue())[1], format)

    def test_size_bounds(self):
        with self.assertRaisesRegex(vision.InputError, "size limit"):
            vision.analyze({"image":fixture("rook"),"max_bytes":1024})

    def test_detection_returns_measured_points_and_normalized_feature(self):
        result = vision.analyze({"image":fixture("rook")})
        self.assertEqual(result["status"],"ready")
        self.assertEqual(len(result["faces"][0]["points"]),5)
        self.assertEqual(len(result["vector"]),128)
        self.assertAlmostEqual(sum(x*x for x in result["vector"]),1,places=5)

    def test_multiple_faces_require_explicit_selection(self):
        first = vision.analyze({"image":fixture("group")})
        self.assertEqual(first["status"],"select_face")
        self.assertEqual(len(first["faces"]),2)
        self.assertNotIn("vector",first)
        picked = vision.analyze({"image":fixture("group"),"face":1})
        self.assertEqual(picked["selected"],1)
        self.assertEqual(picked["status"],"ready")

    def test_no_face_and_softness(self):
        self.assertEqual(vision.analyze({"image":fixture("empty")})["status"],"no_face")
        bad = vision.analyze({"image":fixture("soft")})
        self.assertEqual(bad["status"],"poor_quality")
        self.assertLess(bad["quality"]["sharpness"],35)

    def test_model_integrity(self):
        for model in vision.MODELS:
            self.assertTrue(vision.verified(model))
