from __future__ import annotations

from datetime import timedelta
import unittest

from rssdigest.cli import parse_duration


class SinceWindowTest(unittest.TestCase):
    def test_minutes(self):
        self.assertEqual(parse_duration('90m'), timedelta(minutes=90))

    def test_days(self):
        self.assertEqual(parse_duration('7d'), timedelta(days=7))

    def test_rejects_empty_unit(self):
        with self.assertRaises(ValueError):
            parse_duration('24')
