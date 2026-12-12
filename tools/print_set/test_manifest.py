"""Offline consistency checks for the engineer's one-robot print order."""

from collections import Counter
import csv
import math
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[2] / "mechanical" / "3D-Print-Set"
TRIANGLE = struct.Struct("<12fH")  # normal, three XYZ vertices, attribute bytes
REPEATS = {
    "P16-Long-board-rail.stl": 8,
    "P17-Short-board-rail.stl": 4,
    "P18-Board-spacer-5mm.stl": 24,
}


class PrintSetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "PRINT-ORDER.csv").open(encoding="utf-8-sig", newline="") as order:
            cls.rows = list(csv.DictReader(order))

    def test_order_matches_files_and_repeat_counts(self):
        names = [row["STL filename"] for row in self.rows]
        self.assertEqual(len(names), 22)
        self.assertEqual(len(set(names)), 22)
        self.assertEqual(
            {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*.stl")},
            {f"01-Print-set/{name}" for name in names},
        )
        self.assertEqual(sum(int(row["Quantity"]) for row in self.rows), 55)
        for row in self.rows:
            name = row["STL filename"]
            with self.subTest(part=name):
                self.assertEqual(row["Folder"], "01-Print-set")
                self.assertEqual(int(row["Quantity"]), REPEATS.get(name, 1))

    def test_binary_stls_match_dimensions_and_have_paired_edges(self):
        for row in self.rows:
            name = row["STL filename"]
            with self.subTest(part=name):
                data = (ROOT / "01-Print-set" / name).read_bytes()
                self.assertGreater(len(data), 84)
                count = struct.unpack_from("<I", data, 80)[0]
                self.assertEqual(len(data), 84 + count * TRIANGLE.size)

                edges = Counter()
                vertices = set()
                for triangle in TRIANGLE.iter_unpack(data[84:]):
                    a, b, c = triangle[3:6], triangle[6:9], triangle[9:12]
                    vertices.update((a, b, c))
                    edges.update(((a, b), (b, c), (c, a)))
                self.assertTrue(all(math.isfinite(n) for point in vertices for n in point))
                self.assertTrue(
                    all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()),
                    "Each edge must have exactly one opposite edge",
                )

                expected = [float(n) for n in row["Size X x Y x Z (mm)"].split(" x ")]
                for axis, values, size in zip("XYZ", zip(*vertices), expected, strict=True):
                    self.assertGreater(size, 0)
                    # Manifest dimensions are rounded to 0.1 mm. STL uses float32.
                    self.assertAlmostEqual(max(values) - min(values), size, delta=0.0501, msg=axis)
