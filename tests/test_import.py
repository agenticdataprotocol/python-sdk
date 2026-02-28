"""Smoke test: verify the package can be imported."""

import unittest


class TestImport(unittest.TestCase):
    def test_import_adp_sdk(self) -> None:
        import adp_sdk

        self.assertIsNotNone(adp_sdk)
