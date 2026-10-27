import unittest

import emberestimate
from emberestimate.cli import main


class SmokeTests(unittest.TestCase):
    def test_import(self):
        self.assertEqual(emberestimate.__version__, "0.1.0")

    def test_cli_help(self):
        with self.assertRaises(SystemExit) as result:
            main(["--help"])
        self.assertEqual(result.exception.code, 0)
