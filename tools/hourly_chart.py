"""Po uruchomieniu predict odtwórz wykres dobowy z wyników RP1."""
from pathlib import Path
import json

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def hourly_counts():
    test = pd.read_csv(ROOT / "materials/test.csv.gz", usecols=["ts", "label"])
    pred = pd.read_csv(ROOT / "predictions.csv", usecols=["row", "alarm"])
    if not pd.Index(pred.row).equals(test.index):
        raise ValueError("Predykcje muszą obejmować wszystkie wiersze z test.csv.gz.")
    time = pd.to_datetime(test.ts, unit="s", utc=True)
    false = pred.alarm.eq(1) & test.label.eq(0)
    counts = time[false].dt.hour.value_counts().reindex(range(24), fill_value=0)
    record = json.loads((ROOT / "report/pomiary.json").read_text(encoding="utf-8"))["RP1"]
    if time.dt.date.nunique() != 1 or (counts.sum(), counts.max()) != (record["fp"], record["fixed"]):
        raise ValueError("Wyniki nie zgadzają się z pomiarem RP1.")
    return counts, time.min().strftime("%d.%m.%Y")


def chart(counts, day):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="307" viewBox="0 0 1000 307" role="img">',
        '<title>Fałszywe alarmy RP1 w godzinach UTC</title>',
        '<desc>' + ', '.join(f'{h:02d} UTC — {n}' for h, n in counts.items()) + '</desc>',
        '<rect width="1000" height="307" rx="14" fill="#F2F6FB"/>',
        '<g font-family="DejaVu Sans, sans-serif" fill="#142F4B">',
        '<text x="30" y="38" font-size="21" font-weight="bold">Fałszywe alarmy w pięciu sieciach</text>',
        f'<text x="966" y="38" text-anchor="end" font-size="17">{day} · UTC</text>',
    ]
    baseline = 254
    for tick in (0, 5, 10, 15, 20, 25):
        y = baseline - tick * 7
        style = 'stroke="#B54323" stroke-dasharray="6 5" stroke-width="2"' if tick == 5 else 'stroke="#CEDBE6"'
        parts.append(f'<path d="M56 {y}H968" {style}/>')
        parts.append(f'<text x="44" y="{y+5}" font-size="15" text-anchor="end">{tick}</text>')
    for hour, n in counts.items():
        x = 75 + 38 * hour
        parts.append(f'<text x="{x}" y="281" font-size="15" text-anchor="middle">{hour:02d}</text>')
        if n:
            height = n * 7
            y = baseline - height
            parts.append(f'<rect x="{x-12}" y="{y}" width="24" height="{height}" rx="3" fill="#08786F"/>')
            label_y = min(y-8, baseline-45) if n >= 3 else y-9
            parts.append(f'<text x="{x}" y="{label_y}" font-weight="bold" font-size="16" text-anchor="middle">{n}</text>')
    parts.append('</g></svg>')
    return '\n'.join(parts) + '\n'


if __name__ == "__main__":
    (ROOT / "report/hourly.svg").write_text(chart(*hourly_counts()), encoding="utf-8")
