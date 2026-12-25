from app.database import (
    insert_transaction,
    link_transaction_to_block,
)

from app.services import blockchain


def calculate_demo_risk(
    amount,
    new_payee=False,
    unusual_time=False,
    multiple_transactions=False,
):
    amount = float(amount)

    if amount <= 0:
        raise ValueError("Transaction amount must be greater than zero.")

    risk = 0
    reasons = []

    if amount >= 100000:
        risk += 40
        reasons.append("High transaction amount")

    elif amount >= 50000:
        risk += 25
        reasons.append("Elevated transaction amount")

    if new_payee:
        risk += 20
        reasons.append("New payee")

    if unusual_time:
        risk += 20
        reasons.append("Unusual transaction time")

    if multiple_transactions:
        risk += 20
        reasons.append("Multiple recent transactions")

    risk = min(risk, 100)

    if risk >= 60:
        decision = "High Risk"
    elif risk >= 30:
        decision = "Needs Review"
    else:
        decision = "Low Risk"

    return {
        "risk_score": risk,
        "decision": decision,
        "reasons": reasons,
    }


def process_india_demo_transaction(
    amount,
    sender,
    receiver,
    new_payee=False,
    unusual_time=False,
    multiple_transactions=False,
):
    sender = str(sender).strip()
    receiver = str(receiver).strip()

    if not sender or not receiver:
        raise ValueError("Sender and receiver names are required.")

    assessment = calculate_demo_risk(
        amount=amount,
        new_payee=new_payee,
        unusual_time=unusual_time,
        multiple_transactions=multiple_transactions,
    )

    risk = assessment["risk_score"]
    decision = assessment["decision"]
    reasons = assessment["reasons"]

    # Store High Risk as a flagged transaction.
    fraud_flag = 1 if decision == "High Risk" else 0

    # Save transaction in SQLite.
    transaction_id = insert_transaction(
        sender=sender,
        receiver=receiver,
        amount=float(amount),
        fraud_prediction=fraud_flag,
        mode="india_demo",
    )

    # Create blockchain audit record.
    previous_block = blockchain.get_previous_block()

    transaction_data = {
        "transaction_id": int(transaction_id),
        "mode": "india_demo",
        "amount_inr": float(amount),
        "risk_score": int(risk),
        "decision": decision,
        "risk_reasons": reasons,
    }

    block = blockchain.create_block(
        previous_hash=previous_block["hash"],
        data=transaction_data,
    )

    # Link transaction with its audit block.
    link_transaction_to_block(
        transaction_id=transaction_id,
        block_index=block["index"],
        block_hash=block["hash"],
    )

    return {
        "transaction_id": transaction_id,
        "risk_score": risk,
        "decision": decision,
        "reasons": reasons,
        "block_index": block["index"],
        "block_hash": block["hash"],
    }