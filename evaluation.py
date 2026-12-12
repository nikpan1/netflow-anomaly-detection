"""Miary z notebooka oraz globalne maksima godzinowe."""
import numpy as np
import pandas as pd


def evaluate(test, alarm):
    missing = {"label", "phase"} - set(test)
    if missing:
        raise ValueError(f"Do oceny brakuje kolumn {sorted(missing)}")
    a = np.asarray(alarm, dtype=bool)
    if a.shape != (len(test),) or test.empty:
        raise ValueError("Oczekiwano po jednej decyzji na przepływ i niepustej próbki.")
    y = test.label.to_numpy(dtype=bool)
    hours = float(max((test.ts.max() - test.ts.min()) / 3600, 1))
    false = a & ~y
    fp = int(false.sum())
    fpr = fp / max(int((~y).sum()), 1)
    networks = {}
    for net, idx in test.groupby("network", sort=True).indices.items():
        count = int(false[idx].sum())
        networks[net] = {"fp": count, "fp_h": count / hours}

    # Dla [t, t+3600) wystarczy sprawdzić początki w chwilach FP.
    ts = np.sort(test.ts.to_numpy()[false])
    fixed = rolling = 0
    if fp:
        fixed = int(np.unique(ts // 3600, return_counts=True)[1].max())
        rolling = int((np.searchsorted(ts, ts + 3600, side="left") - np.arange(fp)).max())

    attacks = test.loc[y, ["network", "phase"]].copy()
    attacks["alarm"] = a[y]
    pairs = []
    for (net, phase), g in attacks.groupby(["network", "phase"], sort=True):
        hits = int(g.alarm.sum())
        pairs.append(dict(network=net, phase=phase, flows=len(g), alarms=hits,
                          recall=hits / len(g), detected=hits > 0 and hits / len(g) >= 3 * fpr))
    phases = {}
    for phase in sorted({p["phase"] for p in pairs}):
        rows = [p for p in pairs if p["phase"] == phase]
        phases[phase] = dict(detected=sum(p["detected"] for p in rows), total=len(rows))
    return dict(rows=len(test), attacks=int(y.sum()), alarms=int(a.sum()), hours=hours,
                fp=fp, fp_h=fp / hours, mean_network=fp / hours / len(networks),
                fpr=fpr, precision=int((a & y).sum()) / max(int(a.sum()), 1),
                recall=int((a & y).sum()) / max(int(y.sum()), 1),
                fixed=fixed, rolling=rolling, detected=sum(p["detected"] for p in pairs),
                total=len(pairs), networks=networks, phases=phases, pairs=pairs)
