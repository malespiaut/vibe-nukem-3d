# SPDX-License-Identifier: GPL-2.0-or-later
"""set_map of tools/oracle/dostrace.py: the two bytes of the volume and the level that --replay
sets, 5 and 6 for 1.5 and 1.4, 4 and 5 for 1.3d, on a file of 24 bytes 255. No game file."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dostrace import set_map


def placed(version):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "DEMO1.DMO")
        with open(path, "wb") as f:
            f.write(b"\xff" * 24)
        set_map(path, "E2L3.MAP", version)
        with open(path, "rb") as f:
            return f.read()


class SetMapTest(unittest.TestCase):
    def test_map_bytes(self):
        for version, at in (("1.5", 5), ("1.4", 5), ("1.3d", 4)):
            want = b"\xff" * at + b"\x01\x02" + b"\xff" * (22 - at)
            self.assertEqual(placed(version), want, version)


if __name__ == "__main__":
    unittest.main()
