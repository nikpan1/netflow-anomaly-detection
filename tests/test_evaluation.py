"""Przypadki graniczne w definicjach metryk z zadania."""
import unittest

import pandas as pd

from evaluation import evaluate


class EvaluationTests(unittest.TestCase):
    def test_rolling_window_excludes_right_edge(self):
        data = pd.DataFrame(dict(network=["a", "b", "b"], ts=[3599, 3600, 7199],
                                 phase="", label=0))
        result = evaluate(data, [1, 1, 1])
        self.assertEqual(result["fixed"], 2)
        self.assertEqual(result["rolling"], 2)
        self.assertEqual(result["fp_h"], 3)
        self.assertEqual(result["mean_network"], 1.5)
        self.assertEqual(evaluate(data, [1, 1, 0])["fixed"], 1)
        self.assertEqual(evaluate(data, [1, 1, 0])["rolling"], 2)

    def test_phase_at_exactly_three_times_fpr(self):
        data = pd.DataFrame(dict(network="a", ts=range(16), label=[0]*12 + [1]*4,
                                 phase=[""]*12 + ["phase"]*4))
        alarms = [1] + [0]*11 + [1, 0, 0, 0]
        self.assertEqual(evaluate(data, alarms)["detected"], 1)
        alarms[1] = 1
        self.assertEqual(evaluate(data, alarms)["detected"], 0)
        self.assertEqual(evaluate(data, [0]*16)["detected"], 0)
