"""Lokalny detektor przepływów. Wszystkie transformacje zachowują kolejność pozycyjną."""
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import RobustScaler

LABELS = ("label", "phase", "raw_label")
SEED = 481
BUCKETS = 2**16
BINS = 64
VARIANTS = ("RP", "RPprofil", "GMMmin", "GMMflow")


def inputs(df):
    return df.drop(columns=list(LABELS), errors="ignore")


def name_features(names):
    """Entropia Shannona w bitach na znak, liczona raz dla każdej nazwy."""
    ids, values = pd.factorize(names)
    lengths = np.array([len(s) for s in values])
    entropy = np.zeros(len(values))
    for i, name in enumerate(values):
        if name:
            p = np.array(list(Counter(name).values())) / len(name)
            entropy[i] = -p @ np.log2(p)
    return lengths[ids], entropy[ids]


def windows(d):
    """Minuty [60k, 60k+60) w czasie Unix. transform zwraca oryginalną kolejność."""
    keys = [d.network, d.src_ip, d.proto, d.ts // 60]
    source = d.groupby(keys, sort=False, observed=True)
    burst = d.groupby(keys + [d.dst_ip, d.dst_port, d.state], sort=False, observed=True)
    return [np.log1p(x.to_numpy()) for x in (
        source.ts.transform("size"), source.dst_ip.transform("nunique"),
        source.dst_port.transform("nunique"), source.bytes_out.transform("sum"),
        burst.ts.transform("size"),
    )]


class Features:
    def __init__(self, minute):
        self.minute = minute

    def transform(self, df, fit=False):
        d = df.reset_index(drop=True)
        names = d.fqdn.fillna("").where(d.fqdn.fillna("") != "", d.sni.fillna(""))
        names = names.astype(str).str.lower()
        target = names.where(names != "", d.dst_ip)
        lengths, entropy = name_features(names)
        bo, bi, po, pi, duration = (
            d[c].to_numpy(dtype=float)
            for c in ("bytes_out", "bytes_in", "pkts_out", "pkts_in", "duration")
        )
        log = np.log1p
        cols = [
            log(duration), log(bo), log(bi), log(po), log(pi), log(bo) - log(bi),
            log(bo / np.maximum(po, 1)), log(bi / np.maximum(pi, 1)),
            log((po + pi) / (duration + 0.001)), log(d.dst_port.to_numpy()),
            pi > 0, (d.state != "SF").to_numpy(),
        ]
        # Stały skrót pandas, niezależny od indeksu i losowego ziarna procesu.
        keys = [
            [d.network, d.proto, d.dst_port, d.state],
            [d.network, d.src_ip, d.proto, d.dst_port, d.state],
            [d.network, d.src_ip, d.proto, d.dst_port, target],
        ]
        if fit:
            self.tables = []
        for i, key in enumerate(keys):
            frame = pd.DataFrame(dict(enumerate(key)))
            h = pd.util.hash_pandas_object(frame, index=False).to_numpy()
            idx = (h % BUCKETS).astype(np.intp)
            if fit:
                self.tables.append(np.bincount(idx, minlength=BUCKETS).astype(np.int32))
            cols.append(log(self.tables[i][idx] - int(fit)))
        cols.extend((lengths, entropy))
        if self.minute:
            cols.extend(windows(d))
        return np.column_stack(cols)


class Histograms:
    """Rzadkie przedziały i odległość od zakresu normalnego ruchu."""
    def fit(self, z):
        self.low = z.min(axis=0)
        self.high = z.max(axis=0)
        self.width = np.maximum((self.high - self.low) / BINS, 1e-6)
        ids = self._bins(z)
        counts = np.stack([np.bincount(col, minlength=BINS) for col in ids.T])
        self.cost = -np.log((counts + 0.5) / (len(z) + 0.5 * BINS))
        return self

    def _bins(self, z):
        return np.clip((z - self.low) / self.width, 0, BINS - 1).astype(np.intp)

    def risk(self, z):
        distance = np.maximum(0, np.maximum(self.low - z, z - self.high))
        cost = self.cost[np.arange(z.shape[1]), self._bins(z)]
        cost += np.log1p(distance / self.width)
        return np.partition(cost, -5, axis=1)[:, -5:].mean(axis=1)


class Detector:
    def __init__(self, variant="RP", alarms_per_hour=2):
        if variant not in VARIANTS:
            raise ValueError(f"Nieznana metoda: {variant}")
        self.variant = variant
        self.alarms_per_hour = alarms_per_hour
        self.features = Features(variant != "GMMflow")

    def fit(self, train):
        """Ostatni dzień UTC jest zarezerwowany wyłącznie do kalibracji."""
        data = inputs(train)
        day = data.ts // 86400
        earlier = data.loc[day < day.max()]
        last = data.loc[day == day.max()]
        limit = int(24 * self.alarms_per_hour)
        if earlier.empty or len(last) <= limit:
            raise ValueError("Potrzebne są wcześniejsze dane i pełna doba kalibracji.")
        self.n_fit, self.n_cal = len(earlier), len(last)
        raw = self.features.transform(earlier, fit=True)
        self.scaler = RobustScaler(quantile_range=(5, 95)).fit(raw)
        self.scaler.scale_ = np.maximum(0.25, self.scaler.scale_)
        x = self.scaler.transform(raw)
        rng = np.random.default_rng(SEED)
        if self.variant.startswith("RP"):
            self.projection = np.zeros((x.shape[1], 48))
            for col in self.projection.T:
                col[rng.choice(len(col), 3, replace=False)] = rng.choice([-1, 1], 3) / np.sqrt(3)
        self.profiles = {}
        nets = earlier.network.to_numpy()
        for net in [None, *sorted(pd.unique(nets))]:
            subset = x if net is None else x[nets == net]
            if self.variant.startswith("RP"):
                profile = Histograms().fit(subset @ self.projection)
            else:
                # Dopasowanie na próbce ogranicza koszt EM. Każda sieć ma własną gęstość.
                if len(subset) > 40000:
                    subset = subset[rng.choice(len(subset), 40000, replace=False)]
                profile = GaussianMixture(n_components=12, covariance_type="full",
                                          reg_covar=0.01, random_state=SEED,
                                          max_iter=150).fit(subset)
            self.profiles[net] = profile
        calibration = self.score(last)
        # Znak > pozostawia najwyżej limit alarmów, również przy remisach.
        self.threshold = float(np.partition(calibration, -limit - 1)[-limit - 1])
        self.calibration_alarms = int((calibration > self.threshold).sum())
        return self

    def score(self, df):
        if df.empty:
            return np.empty(0)
        raw = self.features.transform(df)
        x = self.scaler.transform(raw)
        result = np.empty(len(df))
        for net, idx in df.groupby("network", sort=False, observed=True, dropna=False).indices.items():
            profile = self.profiles.get(net, self.profiles[None])
            if self.variant.startswith("RP"):
                result[idx] = profile.risk(x[idx] @ self.projection)
            else:
                result[idx] = -profile.score_samples(x[idx])
        if self.variant == "RPprofil":
            # Dodatkowy koszt rzadkości usługi, źródła i celu.
            # Wygasa po 100 wystąpieniach danego klucza.
            rarity = np.maximum(0, np.log(101) - raw[:, 12:15])
            result += 0.55 * rarity.sum(axis=1)
        return result

    def predict(self, df):
        return (self.score(df) > self.threshold).astype(np.int8)
