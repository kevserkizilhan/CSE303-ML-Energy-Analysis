# Experimental Analysis of Logistic Regression, KNN and Random Forest

CSE303 Algorithm Analysis – group project

## Project Overview

We compare three classification algorithms by time, memory, estimated energy and classification performance, and relate the measurements to their Big-O complexity. Each model is trained with 25%, 50% and 100% of the training set and every configuration is repeated 5 times: 3 × 3 × 5 = **45 experiments**.

Energy values are **software estimates** from CodeCarbon (CPU + RAM), not power-meter measurements.

## Dataset

[OpenML electricity](https://www.openml.org/d/151) (data_id 151): 45,312 half-hour records of the New South Wales electricity market, 8 features and two classes (UP / DOWN). The split is a stratified random 80/20 split: 36,249 training and 9,063 test samples.

## Algorithms

| Algorithm | Settings | Training | Inference (m samples) |
|---|---|---|---|
| Logistic Regression | lbfgs, C = 1 | O(T·n·d) | O(m·d) |
| K-Nearest Neighbors | k = 5, kd-tree | O(d·n log n) | O(m·d·log n) average, O(m·n·d) worst |
| Random Forest | 100 trees | Θ(B·K·n log² n) average | O(m·B·log n) average |

n: training samples, d: features, T: iterations, B: trees, K: features tried per split.

## Installation

Python 3.12 or newer is required (the experiment used 3.13.7). `requirements.txt` contains the library versions of the experiment.

```bash
python -m venv venv
```

```bash
venv\Scripts\activate
```

```bash
pip install -r requirements.txt
```

On Linux or macOS the second command is `source venv/bin/activate`. A detailed Windows guide in Turkish is in [KURULUM_VE_CALISTIRMA.md](KURULUM_VE_CALISTIRMA.md).

## How to Run

| Command | What it does |
|---|---|
| `python main.py --test` | Quick check with synthetic data; writes to `test_output/` |
| `python main.py --out new_run` | Full experiment (about 20 minutes on our laptop); writes to `new_run/` |
| `python main.py --reanalyze` | Rebuilds `summary.csv` and the figures from `results/results.csv` |
| `python tools/build_paper_ieee.py` | Builds the Word paper from the results |

The program does not overwrite an existing `results.csv`, so the results used in the paper are safe.

## Results

Mean of 5 runs with the full training set:

| Model | Training time | Inference time | Training energy | Inference energy | Training RAM increase | F1-score |
|---|---|---|---|---|---|---|
| Logistic Regression | 0.072 s | 0.003 s | 2.27 J | 0.05 J | 9.2 MB | 0.741 |
| KNN | 0.123 s | 0.298 s | 2.94 J | 7.39 J | 8.8 MB | 0.835 |
| Random Forest | 4.39 s | 0.164 s | 122.2 J | 4.37 J | 62.6 MB | 0.906 |

Random Forest has the best F1-score and the highest training cost. KNN is cheap to train but has the most expensive inference. Logistic Regression is the cheapest model.

**About the energy columns:** `logs/run_log.txt` shows higher energy values than the CSV files. The log was written while the total still contained CodeCarbon's GPU estimate. The models never use the GPU, so this part was removed: CSV energy = log energy − GPU energy. The GPU values are still in `energy_logs/emissions.csv`. New runs also store them in two extra columns (`train_gpu_energy_excluded_j`, `inference_gpu_energy_excluded_j`).

## Project Structure

```
main.py                     experiment, measurements, summary and figures
CALISTIR.bat                Windows: installation, test and full experiment in one step
requirements.txt            libraries
results/                    results.csv (45 runs), summary.csv, system and dataset information
figures/                    five figures
energy_logs/emissions.csv   CodeCarbon log (90 measurement windows)
logs/                       console output of the original run
paper/                      original paper and revised version (DOCX + PDF)
tools/                      paper text, build script and IEEE template
KURULUM_VE_CALISTIRMA.md    installation guide (Turkish)
PROJE_ANLATIMI.md           project explanation for the presentation (Turkish)
SAVUNMA_HAZIRLIK.md         code guide, questions and answers (Turkish)
```

## Group Members

| Student ID | Name |
|---|---|
| 230610025 | Eda Nur Akbolat |
| 230610050 | Kevser Kızılhan |
| 230610041 | Zeynep Güneş |
| 230610061 | Şevval Dağ |
