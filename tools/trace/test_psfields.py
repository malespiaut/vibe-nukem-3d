# SPDX-License-Identifier: GPL-2.0-or-later
"""The player tables of tools/trace/psfields.py: each covers its record end to end with no gap,
the 1.3D offsets the trace reads are those stated here, and the CRC32 of each table's text is
stated here, so that a changed row fails. No game file."""
import os
import sys
import unittest
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from psfields import PS_FIELDS, PS13_FIELDS


class TablesTest(unittest.TestCase):
    def test_tile(self):
        for fields, size in ((PS_FIELDS, 911), (PS13_FIELDS, 1362)):
            end = 0
            for name, off, sz, n in fields:
                self.assertEqual(off, end, name)
                end = off + sz * n
            self.assertEqual(end, size)

    def test_13d_offsets(self):
        at = {name: (off, sz, n) for name, off, sz, n in PS13_FIELDS}
        want = {'posx': (532, 4, 1), 'posy': (536, 4, 1), 'posz': (540, 4, 1), 'ang': (640, 2, 1),
                'visibility': (616, 4, 1), 'scream_voice': (1298, 4, 1), 'palette': (1345, 4, 1)}
        for name, row in want.items():
            self.assertEqual(at[name], row, name)

    def test_text(self):
        self.assertEqual('%08x' % zlib.crc32(repr(PS_FIELDS).encode()), 'cea90d81')
        self.assertEqual('%08x' % zlib.crc32(repr(PS13_FIELDS).encode()), '2bbcbadf')


if __name__ == '__main__':
    unittest.main()
