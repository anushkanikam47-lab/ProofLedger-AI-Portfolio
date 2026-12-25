from pathlib import Path
import joblib
import pandas as pd

# Locate saved model files
PROJECT_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = PROJECT_DIR / "models"

MODEL_PATH = MODEL_DIR / "fraud_model.joblib"
FEATURE_PATH = MODEL_DIR / "feature_names.joblib"

# Load the trained model
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"Trained model not found: {MODEL_PATH}")

if not FEATURE_PATH.exists():
    raise FileNotFoundError(f"Feature names not found: {FEATURE_PATH}")

model = joblib.load(MODEL_PATH)
feature_names = joblib.load(FEATURE_PATH)


def predict_fraud(transaction_features):
    """
    Predict fraud using all 30 features of a transaction.

    transaction_features must be a dictionary or pandas Series
    containing the required dataset features.
    """

    if isinstance(transaction_features, pd.Series):
        transaction_features = transaction_features.to_dict()

    if not isinstance(transaction_features, dict):
        raise TypeError("Transaction features must be a dictionary or pandas Series.")

    missing_features = [
        feature for feature in feature_names
        if feature not in transaction_features
    ]

    if missing_features:
        raise ValueError(
            f"Missing required transaction features: {missing_features}"
        )

    input_data = pd.DataFrame(
        [transaction_features],
        columns=feature_names
    )

    prediction = int(model.predict(input_data)[0])

    fraud_probability = float(
        model.predict_proba(input_data)[0][1]
    )

    return {
        "prediction": prediction,
        "fraud_probability": fraud_probability
    }
    