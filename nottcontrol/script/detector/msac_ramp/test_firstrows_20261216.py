"""Geometry and blob-deficit checks for the 16 Dec first-row script."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

import firstrows_20261216 as fr


class DetectorCoordinateTests(unittest.TestCase):
    def test_array_row_zero_is_ystart(self) -> None:
        y = fr.detector_y(948, 32)
        self.assertEqual(int(y[0]), 948)
        self.assertEqual(int(y[-1]), 979)
        self.assertEqual(int(y[7]), 955)

    def test_region_median_uses_detector_coordinates(self) -> None:
        image = np.zeros((32, 18), dtype=np.float64)
        image[0, :] = 18_000
        image[1, :] = 33_000
        self.assertEqual(fr.region_median(image, 1006, 948, 1006, 1023, 948, 948), 18_000)
        self.assertEqual(fr.region_median(image, 1006, 948, 1006, 1023, 949, 949), 33_000)


class BlobDeficitTests(unittest.TestCase):
    def test_deficit_is_outside_minus_inside_and_jump_is_ndr2_minus_ndr1(self) -> None:
        ndr1 = np.full((32, 18), 40_000.0)
        ndr2 = np.full((32, 18), 40_000.0)
        ys = fr.detector_y(948, 32)
        xs = fr.detector_x(1006, 18)
        y_in = (ys >= 955) & (ys <= 977)
        x_in = (xs >= 1010) & (xs <= 1022)
        ndr1[np.ix_(y_in, x_in)] = 38_500.0
        ndr2[np.ix_(y_in, x_in)] = 39_800.0
        got = fr.blob_metrics(ndr1, ndr2, 1006, 948)
        self.assertEqual(got["ndr1_inside"], 38_500.0)
        self.assertEqual(got["ndr1_outside"], 40_000.0)
        self.assertEqual(got["deficit"], 1_500.0)
        self.assertEqual(got["jump"], 1_300.0)
        self.assertGreater(got["n_inside"], 0)


if __name__ == "__main__":
    unittest.main()
