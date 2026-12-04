#!/usr/bin/env python3
"""
CardioXAI: Automated Real-World Dataset Acquisition Script.

Downloads all five authentic public datasets used in the study:
1. Primary CVD Cohort: Kaggle Cardiovascular Disease Dataset (70,000 records)
2. Secondary T2D Cohort: CDC BRFSS 2015 Diabetes Health Indicators (70,692 records)
3. External Clinical Cross-Check: UCI Heart Disease Cleveland Subset (303 records)
4. Symptomatic Contrast: UCI Early Stage Diabetes Risk Prediction (520 records)
5. Real Missingness & Exact Framingham: CDC NHANES 2015-2016 (_I) & 2017-2018 (_J)
"""

import os
import sys
import zipfile
import urllib.request

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT_DIR, 'data')
NHANES_DIR = os.path.join(DATA_DIR, 'nhanes')
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(NHANES_DIR, exist_ok=True)

CSV_DATASETS = {
    'cardio_train.csv': 'https://raw.githubusercontent.com/caravanuden/cardio/master/cardio_train.csv',
    'heart_uci.csv': 'https://raw.githubusercontent.com/sharmaroshan/Heart-UCI-Dataset/master/heart.csv',
    'diabetes_brfss.csv': 'https://raw.githubusercontent.com/RomenJ/CorrDiabetesKaggle70k/main/diabetes_binary_5050split_health_indicators_BRFSS2015.csv',
}

NHANES_TABLES = [
    'DEMO', 'BPX', 'BPQ', 'BMX', 'TCHOL', 'HDL', 'GHB',
    'DIQ', 'MCQ', 'SMQ', 'ALQ', 'PAQ', 'SLQ', 'HUQ', 'DR1TOT'
]


def download_file(url: str, dest_path: str):
    if os.path.exists(dest_path) and os.path.getsize(dest_path) > 1000:
        print(f"[OK] {os.path.relpath(dest_path, ROOT_DIR)} already exists. Skipping.")
        return
    print(f"[*] Downloading {os.path.basename(dest_path)}...")
    try:
        urllib.request.urlretrieve(url, dest_path)
        print(f"[SUCCESS] Saved {os.path.relpath(dest_path, ROOT_DIR)} ({os.path.getsize(dest_path):,} bytes).")
    except Exception as exc:
        print(f"[ERROR] Failed {url}: {exc}", file=sys.stderr)


def download_uci_early_diabetes():
    dest_csv = os.path.join(DATA_DIR, 'diabetes_data_upload.csv')
    if os.path.exists(dest_csv) and os.path.getsize(dest_csv) > 1000:
        print("[OK] data/diabetes_data_upload.csv already exists. Skipping.")
        return
    zip_path = os.path.join(DATA_DIR, 'uci_diab.zip')
    url = 'https://archive.ics.uci.edu/static/public/529/early+stage+diabetes+risk+prediction+dataset.zip'
    download_file(url, zip_path)
    if os.path.exists(zip_path):
        with zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(DATA_DIR)
        os.remove(zip_path)


def main():
    print("=" * 72)
    print("CardioXAI: Downloading Authentic Multi-Cohort Datasets")
    print("=" * 72)
    for fname, url in CSV_DATASETS.items():
        download_file(url, os.path.join(DATA_DIR, fname))
    download_uci_early_diabetes()

    for year, suf in [('2015', '_I'), ('2017', '_J')]:
        for tbl in NHANES_TABLES:
            fname = f'{tbl}{suf}.XPT'
            url = f'https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{year}/DataFiles/{fname}'
            download_file(url, os.path.join(NHANES_DIR, fname))

    print("\nAll multi-cohort files ready in:", DATA_DIR)


if __name__ == '__main__':
    main()
