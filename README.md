# About

**NetFlow Anomaly Detector** · Nikodem Panknin · AI tool — OpenAI Codex (ChatGPT)

[Explore the notebook](detector_notebook.ipynb) · [Read the report in Polish](report/RAPORT.md) · [Compare 10 models](report/pomiary.json) · [Download the project and trained model](https://github.com/nikpan1/netflow-anomaly-detection/raw/refs/heads/master/NetFlow_Nikodem_Panknin.zip)

### How RP1 works

RP1 learns a separate set of histograms for each network from unlabeled traffic. Rare combinations of features receive higher scores.

```mermaid
flowchart LR
    flow["17 flow<br/>features"] --> project
    window["5 one-minute<br/>aggregates"] --> project
    project("48 projections<br/>3 features each") --> hist("Score rarity<br/>with learned<br/>histograms")
    hist --> risk("Mean of the<br/>top 5 scores")
    risk --> check{"Above<br/>threshold?"}
    check -->|Yes| alert(["1 · Alert"])
    check -->|No| pass(["0 · No alert"])

    classDef input fill:#E8F1FF,stroke:#4575BE,color:#15396B
    classDef transform fill:#DDF7F1,stroke:#198576,color:#0B5049
    classDef score fill:#173B56,stroke:#5396B7,color:#FFFFFF
    classDef decision fill:#FFF1CF,stroke:#BF8319,color:#6C4306
    classDef alarm fill:#FFE6DE,stroke:#CE5538,color:#8C2B16,stroke-width:2px
    classDef normal fill:#ECF2F7,stroke:#70889D,color:#263F54
    class flow,window input
    class project,hist transform
    class risk score
    class check decision
    class alert alarm
    class pass normal
    linkStyle default stroke:#758EA4,stroke-width:1.6px
```

*Test flow #6,421 scored **15.12**, above the calibrated threshold of **12.19**, so RP1 raised an alert.*

### Test results

Across **515,018 flows**, RP1 detected **22 of 30 network–attack phase pairs** with **86 false alarms**. The Isolation Forest baseline detected 19 pairs with 608 false alarms.

![Hourly false alarms across five networks. The peak was 24 between 14:00 and 15:00 UTC.](report/hourly.svg)

*RP1 averaged 3.58 false alarms per hour. It exceeded the five-alarm budget (dashed line) in 5 of 24 hours.*

## Usage

Use **Python 3.12**. The repository includes the [datasets](https://github.com/nikpan1/netflow-anomaly-detection/tree/master/materials) in `materials/`. If you downloaded the ZIP, place `test.csv.gz` next to `netflow.py`. Run these commands from the project root.

```bash
python -m pip install -r requirements.txt
python netflow.py predict
python netflow.py evaluate
```

`predictions.csv` contains a risk score and a decision for each flow in input order (1 = alert). Evaluation writes the results to `metrics.json`. Keep all flows from the same UTC minute together when processing batches.

In Jupyter, open `detector_notebook.ipynb` and select **Run All**.

## Training

The project includes a trained `model.pkl`. Keep `detector.py` alongside it. To retrain RP1, place `train.csv.gz` in the same directory as the test data and run the following commands.

```bash
python netflow.py train
python netflow.py evaluate --model model_retrained.pkl
```

<details>
<summary>Reproduce the results from a repository checkout</summary>

RP1 learned from normal traffic recorded on March 8–10, 2025. March 11 served as the calibration day for the alert threshold. We used the March 12 test set to compare models, so independent validation requires fresh data.

After running `predict`, run the tests, regenerate the chart and verify the ZIP against the source files.

```bash
python -m unittest discover -s tests
python tools/hourly_chart.py
python tools/build_zip.py --check
```

</details>

Course data adapted from the [AIT Netflow Data Set](https://doi.org/10.5281/zenodo.13168643) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
