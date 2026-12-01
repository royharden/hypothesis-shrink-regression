"""Check the shrink contract with and without the shrink phase."""

from __future__ import annotations

import unittest

import shrink_regression


class ShrinkRegressionTests(unittest.TestCase):
    def test_pinned_shrink_contract(self) -> None:
        ok, report = shrink_regression.evaluate(shrink=True)
        print(report, flush=True)
        self.assertTrue(ok, report)
        self.assertIn(shrink_regression.PIN, report)
        self.assertIn("checks=9 failed=0", report)

    def test_no_shrink_negative_control_fails(self) -> None:
        ok, report = shrink_regression.evaluate(shrink=False)
        print(report, flush=True)
        self.assertFalse(ok, report)
        self.assertIn("shrink_phase=off", report)
        self.assertIn("FAIL integers_toward_zero", report)
        self.assertIn("FAIL filter_rejects_zero_target", report)
        self.assertIn("checks=9 failed=2", report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
