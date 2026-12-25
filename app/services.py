
from app.ai_engine import predict_fraud
from app.database import (
    insert_transaction,
    link_transaction_to_block,
)
from app.blockchain import Blockchain


blockchain = Blockchain()


def process_dataset_transaction(transaction_features, sample_id):

    # Predict fraud using the trained dataset model.
    result = predict_fraud(transaction_features)

    prediction = result["prediction"]
    probability = result["fraud_probability"]
    amount = float(transaction_features["Amount"])

    # Save transaction and capture its database ID.
    transaction_id = insert_transaction(
        sender=f"Dataset sample {sample_id}",
        receiver="Credit Card Dataset",
        amount=amount,
        fraud_prediction=prediction,
        mode="dataset",
    )

    # Prepare audit information.
    previous_block = blockchain.get_previous_block()

    transaction_data = {
        "transaction_id": int(transaction_id),
        "mode": "dataset",
        "sample_id": int(sample_id),
        "amount": amount,
        "fraud_prediction": int(prediction),
        "fraud_probability": float(probability),
    }

    # Create and permanently save the blockchain block.
    block = blockchain.create_block(
        previous_hash=previous_block["hash"],
        data=transaction_data,
    )

    # Link the transaction to its blockchain block.
    link_transaction_to_block(
        transaction_id=transaction_id,
        block_index=block["index"],
        block_hash=block["hash"],
    )

    return {
        "transaction_id": transaction_id,
        "prediction": prediction,
        "fraud_probability": probability,
        "block_index": block["index"],
        "block_hash": block["hash"],
    }
