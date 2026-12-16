"""Checks for the beam-versus-DIT geometry and the log DIT parser."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

import beam_vs_dit as beam


class LogAndTimeTests(unittest.TestCase):
    def test_decimal_comma(self) -> None:
        self.assertEqual(beam.parse_dit("0,01"), 0.01)
        self.assertEqual(beam.parse_dit("1,4"), 1.4)
        self.assertAlmostEqual(beam.parse_dit("0,68"), 0.68)

    def test_pixel_time_scales_from_the_32_window_and_not_onto_the_full_frame(self) -> None:
        self.assertAlmostEqual(beam.pixel_time_estimate_s(32, 32, False), 0.010)
        self.assertAlmostEqual(beam.pixel_time_estimate_s(128, 128, False), 0.160)
        self.assertAlmostEqual(beam.pixel_time_estimate_s(64, 32, False), 0.020)
        self.assertEqual(beam.pixel_time_estimate_s(2048, 2048, True), 1.48)

    def test_wheel(self) -> None:
        self.assertEqual(beam.wheel_state("Open"), "ON")
        self.assertEqual(beam.wheel_state("Closed"), "OFF")
        self.assertEqual(beam.wheel_state(""), "ambiguous")


class SpotGeometryTests(unittest.TestCase):
    def test_box_is_21_squared_and_holds_the_beam(self) -> None:
        image = np.zeros((32, 32), dtype=np.float64)
        image[16, 16] = 100.0
        self.assertEqual(beam.box_median(image, 969, 929), 0.0)
        image[16, 16] = 0.0
        image[6:27, 6:27] = 1.0
        self.assertEqual(beam.box_median(image, 969, 929), 1.0)

    def test_channel_edges_are_outside_the_spot_box(self) -> None:
        self.assertEqual(beam.channel_in_spot(), [])

    def test_annulus_does_not_fit_in_the_32_window(self) -> None:
        mask = beam.annulus_mask(32, 32, 969, 929, False)
        self.assertLess(int(mask.sum()), 200)


if __name__ == "__main__":
    unittest.main()
