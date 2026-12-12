"""Trening, predykcja i ewaluacja z wiersza poleceń lub notebooka."""
import argparse
import hashlib
import json
from pathlib import Path
from time import perf_counter

import cloudpickle
import numpy as np
import pandas as pd

from detector import Detector, inputs, VARIANTS
from evaluation import evaluate
from series import SeriesDetector

DEFAULT = "RP1"
METHODS = (*VARIANTS, "RPserie")


def data_file(name):
    """W repozytorium dane są w materials/, w paczce obok skryptu."""
    root = Path(__file__).resolve().parent
    original = root / "materials" / name
    return original if original.is_file() else root / name


def read_csv(path):
    if not Path(path).is_file():
        raise FileNotFoundError(
            f"Brak pliku {path}. Umieść oryginalny CSV z zajęć w katalogu projektu "
            "albo wskaż poprawną ścieżkę."
        )
    return pd.read_csv(path, keep_default_na=False)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def train_model(source, destination, choice=DEFAULT):
    method = choice.removesuffix("1")
    rate = 1 if choice.endswith("1") else 2
    model = (SeriesDetector("RP", rate) if method == "RPserie" else Detector(method, rate))
    model.fit(read_csv(source))
    Path(destination).write_bytes(cloudpickle.dumps(model))
    print(f"Dopasowanie {model.n_fit}, kalibracja {model.n_cal}, "
          f"alarmy na kalibracji {model.calibration_alarms}.")
    print(f"Zapisano {destination}, próg {model.threshold}, SHA-256 {sha256(destination)}")


def load_model(path):
    if not Path(path).is_file():
        raise FileNotFoundError(f"Brak {path}. Rozpakuj model z ZIP lub wykonaj trening.")
    return cloudpickle.loads(Path(path).read_bytes())


def describe(metrics):
    m = metrics
    print(f"Wykryte pary {m['detected']}/{m['total']} | "
          f"FP {m['fp']} | globalnie {m['fp_h']:.3f} FP/h | "
          f"średnio na sieć {m['mean_network']:.3f} FP/h")
    print(f"Maksimum FP w godzinie UTC {m['fixed']}, w ruchomych 60 min {m['rolling']}")
    print(f"FPR {m['fpr']:.6%} | czułość {m['recall']:.3%} | precyzja {m['precision']:.3%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("train", "predict", "evaluate"):
        p = sub.add_parser(cmd)
        if cmd == "train":
            p.add_argument("--variant", choices=[m + s for m in METHODS for s in ("", "1")],
                           default=DEFAULT)
            p.add_argument("--input", default=data_file("train.csv.gz"))
            p.add_argument("--model", default="model_retrained.pkl")
        else:
            p.add_argument("--input", default=data_file("test.csv.gz"))
            p.add_argument("--model", default="model.pkl")
            p.add_argument("--output", default="predictions.csv" if cmd == "predict" else "metrics.json")
    args = parser.parse_args()
    try:
        run(args)
    except (FileNotFoundError, ValueError) as error:
        parser.error(str(error))


def run(args):
    if args.command == "train":
        train_model(args.input, args.model, args.variant)
        return
    model = load_model(args.model)
    data = read_csv(args.input)
    x = inputs(data)
    if args.command == "predict":
        score = model.score(x)
        # Decyzja jak w predict, bez ponownego liczenia tych samych cech.
        decisions = (score > model.threshold).astype(np.int8)
        pd.DataFrame(dict(row=np.arange(len(x)), score=score, alarm=decisions)).to_csv(
            args.output, index=False
        )
        print(f"Zapisano {len(x)} wierszy w {args.output}, alarmów {decisions.sum()}.")
    else:
        start = perf_counter()
        decisions = model.predict(x)
        elapsed = perf_counter() - start
        result = evaluate(data, decisions)
        result.update(seconds=elapsed, sha256=sha256(args.model))
        describe(result)
        print(pd.DataFrame(result["phases"]).T)
        print(f"predict {elapsed:.3f} s, pełne wyniki w {args.output}")
        Path(args.output).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
