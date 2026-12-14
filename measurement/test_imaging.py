"""Exercise the same image operations used by preview and strip rendering."""
import unittest

from PIL import Image, ImageDraw
import numpy as np

from overlay import font


class Imaging(unittest.TestCase):
    def test_frame_preview_and_transparent_label(self):
        frame = Image.fromarray(np.zeros((720, 1280, 3), dtype=np.uint8))
        frame.thumbnail((640, 390))
        self.assertEqual(frame.size, (640, 360))
        strip = Image.new("RGBA", (576, 88))
        ImageDraw.Draw(strip).text((10, 10), "+13.0°", font=font(25, True), fill="white")
        self.assertEqual(strip.getchannel("A").getextrema(), (0, 255))
