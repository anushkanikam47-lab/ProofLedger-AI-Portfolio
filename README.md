# ProofLedger AI — Intelligent Fraud Detection & Audit Platform

ProofLedger AI is a Python-based fraud detection platform combining machine learning, transaction risk analysis, fraud alert management, and a SHA-256 hash-linked audit ledger.

It provides an interactive Streamlit dashboard with two operating modes: benchmark dataset analysis and an India-focused demonstration mode.

## Key Features

- **Machine Learning Fraud Detection:** Random Forest classification.
- **Transaction Risk Analysis:** Risk-based transaction assessment.
- **India Demo Mode:** Demonstration using fictional Indian names and INR amounts.
- **Fraud Alert Management:** Search, filter, review, and export fraud alerts.
- **SHA-256 Audit Ledger:** Hash-linked records for tamper-evident auditing.
- **SQLite Database:** Persistent transaction, alert, and ledger storage.
- **Interactive Dashboard:** Visual analytics using Streamlit and Plotly.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Machine Learning | Scikit-learn, Random Forest |
| Data Processing | Pandas, NumPy |
| Visualization | Plotly, Matplotlib |
| Dashboard | Streamlit |
| Database | SQLite, SQLAlchemy |
| Security | SHA-256, bcrypt |
| Model Storage | Joblib |

## Project Structure

```text
ProofLedger-AI/
├── app/
│   ├── ai_engine.py
│   ├── blockchain.py
│   ├── config.py
│   ├── database.py
│   ├── demo_services.py
│   ├── services.py
│   ├── ui.py
│   └── utils.py
├── data/
├── models/
│   ├── fraud_model.joblib
│   ├── feature_names.joblib
│   └── metrics.json
├── docs/
├── exports/
├── tests/
├── train_model.py
├── requirements.txt
└── README.md
```

## Operating Modes

### 1. Dataset Mode

Uses a Random Forest model trained on a benchmark credit-card fraud dataset containing anonymized transaction features.

The dataset is not included in this repository. Place the downloaded CSV at `data/creditcard.csv`.

### 2. India Demo Mode

Demonstrates transaction risk assessment using fictional sender and receiver details and INR amounts.

**Note:** This mode uses rule-based risk assessment. It is not a trained or validated Indian banking fraud detection model.

## Model Evaluation

Current Random Forest evaluation results on a held-out benchmark test dataset:

| Metric | Result |
|---|---:|
| Accuracy | 99.95% |
| Precision | 96.00% |
| Recall | 73.47% |
| F1 Score | 83.24% |
| ROC-AUC | 94.78% |
| Average Precision | 85.95% |

These results apply to the benchmark dataset and evaluation setup, not real-world banking performance.

## SHA-256 Audit Ledger

The project implements a local blockchain-style audit mechanism:

- SHA-256 hashing.
- Hash-linked ledger records.
- SQLite-based ledger storage.
- Ledger integrity verification.

This is a local hash-linked audit ledger, not a decentralized public blockchain.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/anushkanikam47-lab/ProofLedger-AI.git
cd ProofLedger-AI
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

### 3. Activate it

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the application

```bash
python -m streamlit run app/ui.py
```

Open `http://localhost:8501` in your browser.

## Dataset Setup

For dataset-based functionality, obtain the benchmark credit-card fraud dataset separately and place it at:

`data/creditcard.csv`

The dataset is excluded from this repository because of its size.

## Project Objectives

- Apply machine learning to fraud classification.
- Work with imbalanced transaction datasets.
- Build transaction monitoring and alert workflows.
- Implement database-backed record management.
- Demonstrate hash-based audit integrity.
- Develop an interactive Python application.

## Disclaimer

ProofLedger AI is an educational and portfolio project. It is not intended for production banking, financial decision-making, or deployment as a real-world fraud prevention system.

---

**Developed as a Computer Engineering portfolio project.**