"""Run with python -m unittest -v test_merge_sort."""
import random
import unittest

from merge_sort import alg2, parallel_alg2


class MergeSortTests(unittest.TestCase):
    def test_required_cases(self):
        rng = random.Random(638)
        cases = {
            "empty": [], "singleton": [7], "duplicates": [4, 1, 4, 2, 1, 4],
            "odd length": [9, -2, 7, 0, 3], "already sorted": list(range(15)),
            "reverse order": list(range(15, 0, -1)),
            "large random": [rng.randrange(-10_000, 10_001) for _ in range(100_003)],
        }
        for name, data in cases.items():
            expected = sorted(data)
            baseline = alg2(data)
            self.assertEqual(baseline, expected)
            for workers in (1, 2, 3, 4):
                with self.subTest(case=name, workers=workers):
                    result = parallel_alg2(data, workers)
                    self.assertEqual(result, baseline)
                    self.assertEqual(result, expected)

    def test_more_workers_than_values(self):
        self.assertEqual(parallel_alg2([2, 1], 8), [1, 2])

    def test_invalid_worker_count(self):
        with self.assertRaises(ValueError):
            parallel_alg2([1], 0)


if __name__ == "__main__":
    unittest.main()
