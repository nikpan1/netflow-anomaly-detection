# About

**NetFlow Anomaly Detector** · Nikodem Panknin · AI tool — OpenAI Codex (ChatGPT)

[Notebook](detector_notebook.ipynb) · [Schemat i raport](report/RAPORT.md) · [Wyniki 10 wariantów](report/pomiary.json) · [Pobierz ZIP z modelem](https://github.com/nikpan1/netflow-anomaly-detection/raw/refs/heads/master/NetFlow_Nikodem_Panknin.zip)

Detektor RP1 uczy się normalnego ruchu sieciowego bez etykiet. Na 515 018 przepływach wykrył **22 z 30 par sieć–faza** przy **86 fałszywych alarmach**. Dla porównania Isolation Forest wykrył 19 par przy 608 fałszywych alarmach.

![Liczba fałszywych alarmów w każdej godzinie UTC. Szczyt wyniósł 24 alarmy między 14 a 15.](report/hourly.svg)

*Średnio 3,58 fałszywego alarmu na godzinę. W 5 z 24 godzin wynik przekroczył budżet 5 alarmów zaznaczony przerywaną linią.*

## Usage

Użyj **Pythona 3.12**. W repozytorium dane są w [materials](https://github.com/nikpan1/netflow-anomaly-detection/tree/master/materials). Jeśli korzystasz z ZIP-a, umieść `test.csv.gz` obok `netflow.py`. W katalogu projektu wykonaj poniższe polecenia.

```bash
python -m pip install -r requirements.txt
python netflow.py predict
python netflow.py evaluate
```

`predictions.csv` zawiera ryzyko i decyzję dla każdego wiersza (1 = alarm). Ocena trafia do `metrics.json`. RP1 wymaga pełnych minut ruchu UTC. W Jupyterze wybierz **Uruchom wszystko** w notebooku.

## Training

Gotowy `model.pkl` ładuje się z modułem `detector.py`. Aby odtworzyć trening, użyj `train.csv.gz` z tego samego katalogu co plik testowy.

```bash
python netflow.py train
python netflow.py evaluate --model model_retrained.pkl
```

<details>
<summary>Jak odtworzyć pomiar w repozytorium</summary>

Model dopasowano na danych z 8–10 marca 2025 r. Doba 11 marca posłużyła do kalibracji progu. Test z 12 marca był już używany do porównywania modeli. Wynik wymaga potwierdzenia na nowych danych.

Po predykcji uruchom testy, odtwórz wykres i sprawdź zgodność paczki z plikami projektu.

```bash
python -m unittest discover -s tests
python tools/hourly_chart.py
python tools/build_zip.py --check
```

</details>

Dane z zajęć · [AIT Netflow Data Set](https://doi.org/10.5281/zenodo.13168643) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
