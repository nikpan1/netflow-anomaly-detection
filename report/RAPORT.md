# NetFlow Anomaly Detector · RP1

**Nikodem Panknin** · 515 018 przepływów · 5 sieci · 12 marca 2025 UTC

![17 cech przepływu i 5 agregatów z minuty, 48 losowych projekcji i próg dla średniej pięciu najwyższych ocen](algorytm.svg)

Histogramy opisują normalny ruch z 8–10 marca. Im rzadszy wynik projekcji w danej sieci, tym wyższa ocena. Próg RP1 wyznaczono na normalnej dobie 11 marca z celem 24 alarmów. Etykiety posłużyły tylko do oceny.

## Wybór modelu

| Model | Pary sieć–faza | Fałszywe alarmy | FP/h globalnie | FP/h na sieć |
|---|---:|---:|---:|---:|
| Isolation Forest | 19/30 | 608 | 25,33 | 5,07 |
| GMM z oknami | 18/30 | 104 | 4,33 | 0,87 |
| Projekcje RP | 22/30 | 100 | 4,17 | 0,83 |
| **Projekcje RP1** | **22/30** | **86** | **3,58** | **0,72** |
| Projekcje z oceną serii | 23/30 | 179 | 7,46 | 1,49 |

RP1 wykrył tyle samo par co RP przy 14 fałszywych alarmach mniej. Wariant z 23 parami przekroczył budżet 5 FP/h globalnie. Mediana trzech wywołań `predict` dla RP1 na jednym wątku wyniosła **2,46 s**. Model zajmuje **1 028 764 B**.

## Wykryte pary według faz

Para wymaga przynajmniej jednego alarmu i odsetka alarmów w fazie ≥ 3 × globalny odsetek fałszywych alarmów w ruchu normalnym.

| Faza | Isolation Forest | RP1 |
|---|---:|---:|
| `dns_brute_force` | 5/5 | 5/5 |
| `host_discovery` | 5/5 | 5/5 |
| `service_scan` | 5/5 | 5/5 |
| `online_cracking` | 2/4 | **4/4** |
| `web_scan` | 2/5 | **3/5** |
| `webshell` | 0/5 | 0/5 |
| `dns_exfiltration` | 0/1 | 0/1 |

RP1 spełnił limit średnio. Szczyt wyniósł 24 FP w godzinie UTC i 31 w ruchomych 60 minutach. Test był już używany do porównań.

[Wszystkie pomiary](pomiary.json) · SHA-256 pliku `model.pkl`

`e082f4a56c6cd7260ffb0c4f10e53fabfbfbd97b975917e1d5ae0ab847aab411`
