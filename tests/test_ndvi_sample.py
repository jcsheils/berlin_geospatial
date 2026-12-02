import types
import unittest

import numpy as np
import pandas as pd

from tools import ndvi_sample


class NdviSampleTest(unittest.TestCase):
    def test_world_file_points_at_the_upper_left_pixel_centre(self):
        window = types.SimpleNamespace(ix0=1000, ix1=1100, iy0=1900, iy1=2000)
        lines = [float(v) for v in ndvi_sample.world_file(window).split()]
        self.assertEqual(lines, [0.2, 0.0, 0.0, -0.2, 200.1, 399.9])

    def test_compare_accepts_identical_values_and_flags_differences(self):
        old = pd.DataFrame({"tree_id": ["a", "b"], "veg_ndvi_2m": [0.3, np.nan], "pixels_2m": [313, 316]})
        self.assertTrue(ndvi_sample.compare(old.copy(), old)["identical"])
        changed = old.assign(veg_ndvi_2m=[0.31, np.nan])
        result = ndvi_sample.compare(changed, old)
        self.assertFalse(result["identical"])
        self.assertAlmostEqual(result["max_abs_diff"], 0.01)
        filled = old.assign(veg_ndvi_2m=[0.3, 0.2])
        self.assertEqual(ndvi_sample.compare(filled, old)["nan_mismatch"], 1)
        self.assertEqual(ndvi_sample.compare(old.iloc[:1], old)["unmatched"], 1)

    def test_sample_is_fixed_and_keeps_windows_with_enough_young_trees(self):
        rng = np.random.default_rng(0)
        n = 400
        trees = pd.DataFrame({
            "tree_id": [f"strassenbaeume.{i:04d}" for i in range(n)],
            "planting_year": rng.choice([1990, 2010], size=n),
            "x": rng.uniform(0, 1000, size=n),
            "y": rng.uniform(0, 200, size=n),
        })
        first, members = ndvi_sample.sample_windows(n=3, min_young=2, trees=trees)
        second, _ = ndvi_sample.sample_windows(n=3, min_young=2, trees=trees)
        self.assertEqual(list(first.index), list(second.index))
        young = members.groupby("window")["young"].sum()
        self.assertTrue((young.loc[first.index] >= 2).all())
        self.assertEqual(set(members["window"]), set(first.index))


if __name__ == "__main__":
    unittest.main()
