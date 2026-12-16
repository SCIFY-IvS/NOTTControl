"""Flags, frame time, and the edge-column mask for the row-948 survey."""

import unittest

import numpy as np

from row948_survey import (
    bulk_value,
    classify,
    fits_time_unusable,
    frame_time,
    keep_columns,
    linear_fit,
    parse_dit,
    repeat_noise,
)


class TimeTests(unittest.TestCase):
    def test_decimal_comma(self):
        self.assertEqual(parse_dit("0,01"), 0.01)
        self.assertEqual(parse_dit("1,48"), 1.48)

    def test_frmtime_zero_and_one_are_not_the_cadence(self):
        self.assertTrue(fits_time_unusable(0, 0))
        self.assertTrue(fits_time_unusable(1, 0))
        spacing, source = frame_time(0, 0, 0.01, 0)
        self.assertEqual(spacing, 0.01)
        self.assertIn("log DIT", source)
        spacing, source = frame_time(1, 0, 1.48, 0)
        self.assertEqual(spacing, 1.48)
        self.assertNotIn("FITS FRMTIME", source)

    def test_missing_log_is_labelled_assumed(self):
        spacing, source = frame_time(0, 0, None, 0)
        self.assertEqual(spacing, 0.01)
        self.assertIn("assumed", source)

    def test_drops_stretch_the_spacing(self):
        spacing, _ = frame_time(0, 0, 0.01, 2)
        self.assertAlmostEqual(spacing, 0.03)


class FlagTests(unittest.TestCase):
    def test_dark_step_and_none(self):
        flags = classify(18000, 40000, 40100, 0.0, 5.0, 40000, n_fit=10)
        self.assertEqual(flags, ["DARK", "STEP"])
        self.assertEqual(classify(39900, 39920, 39910, 0.1, 5.0, 40000, n_fit=10), [])

    def test_ramp_needs_four_samples_and_a_real_rise(self):
        self.assertEqual(classify(40000, 40000, 42000, 1.0, 5.0, 40000, n_fit=2), [])
        self.assertEqual(classify(40000, 40000, 42000, 0.8, 5.0, 40000, n_fit=4), ["RAMP"])
        self.assertEqual(classify(40000, 40000, 40020, 0.9, 5.0, 40000, n_fit=4), [])

    def test_bulk_is_rows_from_r8(self):
        ndr1 = np.array([0] * 8 + [100] * 24, dtype=float)
        self.assertEqual(bulk_value(ndr1), 100.0)

    def test_edge_columns_drop_only_when_present(self):
        self.assertIsNone(keep_columns(969, 32))
        keep = keep_columns(1008, 32)
        cols = np.arange(1008, 1040)[keep]
        self.assertTrue(np.all((cols < 1022) | (cols > 1026)))
        self.assertNotIn(1024, cols)

    def test_flat_line_has_zero_r2_and_a_line_has_one(self):
        t = np.arange(5, dtype=float)
        slope, _, r2, _ = linear_fit(t, np.full(5, 40.0))
        self.assertEqual((slope, r2), (0.0, 0.0))
        slope, _, r2, _ = linear_fit(t, 10 + 2 * t)
        self.assertAlmostEqual(slope, 2.0)
        self.assertAlmostEqual(r2, 1.0)

    def test_repeat_noise_of_a_constant_step_is_zero(self):
        self.assertEqual(repeat_noise(np.array([1.0, 2.0, 3.0, 4.0])), 0.0)


if __name__ == "__main__":
    unittest.main()
