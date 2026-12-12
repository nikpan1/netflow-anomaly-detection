"""Testy API i zgodności zapisanego modelu bez pełnego treningu."""
import json
from pathlib import Path
import unittest

import numpy as np
import pandas as pd

from netflow import DEFAULT, data_file, inputs, load_model, sha256


class DetectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_model("model.pkl")
        cls.sample = pd.read_csv(data_file("test.csv.gz"), nrows=1000, keep_default_na=False)

    def test_artifact_matches_measurement(self):
        record = json.loads(Path("report/pomiary.json").read_text(encoding="utf-8"))[DEFAULT]
        self.assertEqual(sha256("model.pkl"), record["sha256"])
        self.assertEqual(self.model.threshold, record["threshold"])

    def test_predictions_follow_rows_and_preserve_input(self):
        x = inputs(self.sample)
        self.assertTrue({"label", "phase", "raw_label"}.isdisjoint(x.columns))
        original = x.copy(deep=True)
        risk = self.model.score(x)
        alarm = self.model.predict(x)
        self.assertEqual(risk.shape, (len(x),))
        self.assertTrue(np.isfinite(risk).all())
        np.testing.assert_array_equal(alarm, risk > self.model.threshold)
        pd.testing.assert_frame_equal(x, original)

        order = np.random.default_rng(42).permutation(len(x))
        shuffled = x.iloc[order].copy()
        shuffled.index = np.arange(len(x)) // 2
        np.testing.assert_allclose(self.model.score(shuffled), risk[order])
        np.testing.assert_array_equal(self.model.predict(shuffled), alarm[order])

    def test_unseen_network_and_empty_batch(self):
        x = inputs(self.sample).assign(network="unknown")
        self.assertTrue(np.isfinite(self.model.score(x)).all())
        self.assertEqual(self.model.predict(x.iloc[:0]).shape, (0,))
