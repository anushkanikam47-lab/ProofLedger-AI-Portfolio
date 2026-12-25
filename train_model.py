import os
import json
import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score
)

# Project paths
DATA_PATH = "data/creditcard.csv"
MODEL_DIR = "models"

os.makedirs(MODEL_DIR, exist_ok=True)

print("Loading real credit-card fraud dataset...")

df = pd.read_csv(DATA_PATH)

print("Dataset shape:", df.shape)
print("\nClass distribution:")
print(df["Class"].value_counts())

# Separate features and target
X = df.drop(columns=["Class"])
y = df["Class"]

# Stratified split preserves the fraud/legitimate ratio
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

print("\nTraining samples:", len(X_train))
print("Testing samples:", len(X_test))

print("\nTraining Random Forest model...")

model = RandomForestClassifier(
    n_estimators=100,
    class_weight="balanced_subsample",
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

print("\nEvaluating model...")

predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)[:, 1]

metrics = {
    "accuracy": float(accuracy_score(y_test, predictions)),
    "precision": float(precision_score(y_test, predictions, zero_division=0)),
    "recall": float(recall_score(y_test, predictions, zero_division=0)),
    "f1_score": float(f1_score(y_test, predictions, zero_division=0)),
    "roc_auc": float(roc_auc_score(y_test, probabilities)),
    "average_precision": float(average_precision_score(y_test, probabilities)),
    "confusion_matrix": confusion_matrix(y_test, predictions).tolist()
}

print("\n===== MODEL PERFORMANCE =====")

for name, value in metrics.items():
    print(f"{name}: {value}")

print("\n===== CLASSIFICATION REPORT =====")
print(classification_report(y_test, predictions, zero_division=0))

# Save trained model
joblib.dump(model, os.path.join(MODEL_DIR, "fraud_model.joblib"))

# Save feature names
joblib.dump(
    list(X.columns),
    os.path.join(MODEL_DIR, "feature_names.joblib")
)

# Save evaluation metrics
with open(os.path.join(MODEL_DIR, "metrics.json"), "w") as file:
    json.dump(metrics, file, indent=4)

print("\nModel saved successfully!")
print("Location: models/fraud_model.joblib")
print("Metrics saved: models/metrics.json")
print("Feature names saved: models/feature_names.joblib")
