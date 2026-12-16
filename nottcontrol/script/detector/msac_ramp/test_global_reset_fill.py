"""Checks for the global-reset fill time and the two models."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

import global_reset_fill as fill


class FillTests(unittest.TestCase):
    def test_log_dit_is_used_when_it_matches_the_pixel_clock(self) -> None:
        # 32 x 1024 pixels at 10 µs is 0.328 s. 0.40 s is within a factor of two.
        frame, source, estimate = fill.frame_time_s(0.40, 32 * 1024)
        self.assertEqual(source, "log DIT")
        self.assertAlmostEqual(frame, 0.40)
        self.assertAlmostEqual(estimate, 0.32768)
        # A 0.01 s log value is the small-window DIT, not this frame.
        frame, source, _ = fill.frame_time_s(0.01, 32 * 1024)
        self.assertEqual(source, "pixels x 10 us")
        self.assertAlmostEqual(frame, 0.32768)

    def test_row_time_scales_with_columns_when_the_frame_time_does(self) -> None:
        wide = fill.row_time_s(0.40, 1024)
        narrow = fill.row_time_s(0.24, 1024)
        self.assertAlmostEqual(wide / narrow, 0.40 / 0.24)

    def test_fill_fraction_is_zero_at_reset_and_one_at_the_ceiling(self) -> None:
        fraction = fill.fill_fraction(np.array([10.0, 55.0, 100.0]), 10.0, 100.0)
        self.assertAlmostEqual(fraction[0], 0.0)
        self.assertAlmostEqual(fraction[2], 1.0)

    def test_piecewise_beats_an_exponential_that_starts_at_once(self) -> None:
        time_s = np.linspace(0.0, 0.20, 400)
        truth = fill.piecewise_linear(time_s, 0.08, 0.14)
        piece = fill.fit_piecewise(time_s, truth)
        expo = fill.fit_exponential(time_s, truth)
        self.assertLess(piece["rms"], 0.05)
        self.assertLess(piece["rms"], expo["rms"])
        self.assertAlmostEqual(piece["t90"], 0.08 + 0.9 * 0.06, delta=0.01)

    def test_node_gain_is_about_four_electrons_per_adu_at_40_fF(self) -> None:
        self.assertAlmostEqual(fill.electrons_per_adu(40.0), 4.03, delta=0.05)
        self.assertLess(fill.electrons_per_adu(30.0), fill.electrons_per_adu(50.0))

    def test_trimmed_mean_ignores_a_saturated_pixel(self) -> None:
        values = np.array([10.0] * 8 + [0.0, 65535.0])
        self.assertAlmostEqual(fill.trimmed_mean(values), 10.0)


if __name__ == "__main__":
    unittest.main()
