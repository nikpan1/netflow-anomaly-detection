"""Porównawczy wariant projekcji z dodatkową oceną całej serii."""
import numpy as np
from detector import Detector


class SeriesDetector(Detector):
    def score(self, df):
        risk = super().score(df)
        if not len(risk):
            return risk
        tmp = df.assign(_minute=df.ts // 60, _risk=risk)
        keys = ["network", "_minute", "src_ip", "proto", "dst_ip", "dst_port", "state"]
        group = tmp.groupby(keys, sort=False, observed=True)["_risk"]
        # Seria wielu nietypowych zdarzeń to dodatkowy sygnał.
        pooled = group.transform("mean").to_numpy() + np.log(group.transform("size").to_numpy())
        return risk + 0.6 * np.maximum(pooled - risk, 0)
