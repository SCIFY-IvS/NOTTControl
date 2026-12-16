"""Checks for the multi-ramp reset flags and the log parser."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

import multiramp_reset_check as check


class FlagTests(unittest.TestCase):
    def test_reset_ok_needs_a_deep_unclipped_frame(self) -> None:
        self.assertTrue(check.reset_ok(True, 0.0, 12_000.0, 40_000.0))
        self.assertFalse(check.reset_ok(False, 0.0, 12_000.0, 40_000.0))
        self.assertFalse(check.reset_ok(True, 0.5, 0.0, 40_000.0))
        self.assertFalse(check.reset_ok(True, 0.0, 30_000.0, 40_000.0))
        self.assertFalse(check.reset_ok(True, 0.0, 40_300.0, 40_200.0))

    def test_firstrow_ok_is_windows_only(self) -> None:
        self.assertIsNone(check.firstrow_ok(True, 7_000.0, 7_010.0, 40_000.0))
        self.assertTrue(check.firstrow_ok(False, 15_000.0, 40_000.0, 40_000.0))
        self.assertFalse(check.firstrow_ok(False, 40_800.0, 40_810.0, 40_200.0))
        self.assertFalse(check.firstrow_ok(False, 15_000.0, 15_100.0, 40_000.0))

    def test_wheel_typo_and_open(self) -> None:
        self.assertEqual(check.wheel_state("Open"), "Open")
        self.assertEqual(check.wheel_state("40"), "Open")
        self.assertEqual(check.wheel_state("Closed"), "Closed")
        self.assertEqual(check.wheel_state("Clsoed/open"), "mixed")

    def test_same_inherits_ramp_count_and_idle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.csv"
            path.write_text(
                "Frame,Reads,Drops,DIT,Cold wheel,Notes,Banner\n"
                "130806,100,0,0.05,Clsoed/open,window note,reset per frame\n"
                "131050,100,0,0.01,Open,10 ramps! small window,reset per frame\n"
                "131153,100,0,0.01,Open,Same,reset per frame\n"
                "102642,100,0,0.17,Open,\"IdleMode=\"\"ResetperFrame\"\" plus VRef\", \n"
                "102727,100,0,0.17,Open,Same with 10 ramps,\n"
            )
            log = check.load_log(path)
        self.assertIsNone(log["130806"]["n_ramps_log"])
        self.assertEqual(log["130806"]["idle_source"], "banner")
        self.assertEqual(log["131153"]["n_ramps_log"], 10)
        self.assertEqual(log["102727"]["idle"], "ResetperFrame")
        self.assertEqual(log["102727"]["idle_source"], "inherited")
        self.assertEqual(log["102727"]["n_ramps_log"], 10)
        self.assertEqual(log["130806"]["time_source"], "log DIT")
        self.assertAlmostEqual(log["130806"]["spacing_s"], 0.05)

    def test_gaps_count_a_missing_leading_read_and_a_hole(self) -> None:
        self.assertEqual(check.ndr_gaps([1, 2, 4]), [3])
        self.assertEqual(check.ndr_gaps([2, 3]), [1])
        self.assertEqual(check.missing_ramps([1, 2, 3, 4, 5, 6, 7, 8, 9], 10), [10])

    def test_decimal_comma(self) -> None:
        self.assertAlmostEqual(check.parse_dit("0,01"), 0.01)


if __name__ == "__main__":
    unittest.main()
