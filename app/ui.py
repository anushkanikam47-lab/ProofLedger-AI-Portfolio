
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from app.database import (
    fetch_transactions,
    fetch_ledger_blocks,
    generate_fraud_alerts,
    fetch_fraud_alerts,
    update_fraud_alert_status,
)

from app.services import (
    process_dataset_transaction,
    blockchain,
)

from app.ai_engine import predict_fraud

from app.demo_services import process_india_demo_transaction


# ============================================================
# PROJECT CONFIGURATION
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

DATASET_PATH = PROJECT_DIR / "data" / "creditcard.csv"

METRICS_PATH = PROJECT_DIR / "models" / "metrics.json"


st.set_page_config(
    page_title="ProofLedger AI",
    page_icon="🛡️",
    layout="wide",
)


st.title("🛡️ ProofLedger AI")

st.caption(
    "AI-Powered Fraud Detection and Blockchain Audit System"
)


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Select a page",
    [
        "Dashboard",
        "Dataset Fraud Detection",
        "India Demo Mode",
        "Transactions",
        "Fraud Alerts",
        "Blockchain Ledger",
        "Model Performance",
    ],
)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

@st.cache_data
def load_dataset():
    return pd.read_csv(DATASET_PATH)


def get_transactions(mode=None):

    rows = fetch_transactions(mode)

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(
        [dict(row) for row in rows]
    )


def get_ledger():

    rows = fetch_ledger_blocks()

    if not rows:
        return pd.DataFrame()

    return pd.DataFrame(
        [dict(row) for row in rows]
    )


def format_prediction(value):

    return (
        "Fraud"
        if int(value) == 1
        else "Legitimate"
    )


def load_metrics():

    if METRICS_PATH.exists():

        with open(METRICS_PATH, "r") as file:
            return json.load(file)

    return {}


# ============================================================
# DASHBOARD
# ============================================================

if page == "Dashboard":

    st.header("System Dashboard")

    transactions = get_transactions()

    dataset_transactions = get_transactions("dataset")

    india_transactions = get_transactions("india_demo")

    ledger = get_ledger()

    total = len(transactions)

    if not transactions.empty:

        fraud_count = (
            pd.to_numeric(
                transactions["fraud_prediction"],
                errors="coerce"
            )
            .fillna(0)
            .astype(int) == 1
        ).sum()

    else:

        fraud_count = 0

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Transactions", total)

    col2.metric("Fraud Detected", int(fraud_count))

    col3.metric(
        "Dataset Transactions",
        len(dataset_transactions)
    )

    col4.metric(
        "India Demo Transactions",
        len(india_transactions)
    )

    st.divider()

    st.subheader("Transaction Mode Distribution")

    mode_data = pd.DataFrame({
        "Mode": [
            "Dataset Mode",
            "India Demo Mode"
        ],
        "Transactions": [
            len(dataset_transactions),
            len(india_transactions),
        ],
    })

    fig = px.pie(
        mode_data,
        names="Mode",
        values="Transactions",
        hole=0.45,
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    st.subheader("Recent Transactions")

    if transactions.empty:

        st.info("No transactions available yet.")

    else:

        st.dataframe(
            transactions.head(10),
            width="stretch",
            hide_index=True,
        )

    st.subheader("Blockchain Status")

    col1, col2 = st.columns(2)

    col1.metric(
        "Ledger Blocks",
        len(ledger)
    )

    col2.metric(
        "Ledger Integrity",
        "Valid" if blockchain.is_chain_valid()
        else "Invalid"
    )


# ============================================================
# DATASET FRAUD DETECTION
# ============================================================

elif page == "Dataset Fraud Detection":

    st.header("Dataset Fraud Detection")

    st.info(
        "This mode uses the trained Random Forest model "
        "and the original credit-card benchmark dataset. "
        "Amounts are shown in the dataset's original units."
    )

    if not DATASET_PATH.exists():

        st.error("Dataset file not found.")

        st.stop()

    df = load_dataset()

    st.write("Dataset shape:", df.shape)

    st.write("Dataset preview")

    st.dataframe(
        df.head(10),
        width="stretch",
    )

    st.divider()

    st.subheader("Test a Dataset Transaction")

    sample_id = st.number_input(
        "Dataset row number",
        min_value=0,
        max_value=len(df) - 1,
        value=0,
        step=1,
    )

    if st.button(
        "Analyze Transaction",
        type="primary"
    ):

        try:

            transaction = df.iloc[int(sample_id)]

            features = transaction.drop("Class").to_dict()

            result = process_dataset_transaction(
                features,
                int(sample_id),
            )

            prediction = result["prediction"]

            probability = result["fraud_probability"]

            st.subheader("Prediction Result")

            if int(prediction) == 1:

                st.error(
                    "⚠️ Fraudulent Transaction Detected"
                )

            else:

                st.success(
                    "✅ Legitimate Transaction"
                )

            col1, col2 = st.columns(2)

            col1.metric(
                "Fraud Probability",
                f"{float(probability) * 100:.2f}%"
            )

            col2.metric(
                "Dataset Amount",
                f"{float(features['Amount']):.2f}"
            )

            st.write("Blockchain Audit Hash")

            st.code(result["block_hash"])

        except Exception as error:

            st.error(f"Analysis failed: {error}")


# ============================================================
# INDIA DEMO MODE
# ============================================================

elif page == "India Demo Mode":

    st.header("🇮🇳 India Demo Mode")

    st.warning(
        "Demonstration only. This uses a separate rule-based "
        "risk score, not the trained benchmark Random Forest model. "
        "It is not validated for real Indian banking transactions. "
        "Use fictional sample details only."
    )

    st.subheader("Enter Sample Transaction Details")

    amount = st.number_input(
        "Transaction Amount (₹)",
        min_value=1.0,
        value=5000.0,
        step=500.0,
    )

    sender = st.text_input(
        "Sender Name",
        value="Demo Sender"
    )

    receiver = st.text_input(
        "Receiver Name",
        value="Demo Receiver"
    )

    new_payee = st.checkbox(
        "Is this a new payee?"
    )

    unusual_time = st.checkbox(
        "Is this an unusual transaction time?"
    )

    multiple_transactions = st.checkbox(
        "Were there multiple recent transactions?"
    )

    st.divider()

    if st.button(
        "Analyze and Record Transaction",
        type="primary"
    ):

        if not sender.strip() or not receiver.strip():

            st.error(
                "Please enter both sender and receiver names."
            )

        else:

            try:

                result = process_india_demo_transaction(
                    amount=amount,
                    sender=sender,
                    receiver=receiver,
                    new_payee=new_payee,
                    unusual_time=unusual_time,
                    multiple_transactions=multiple_transactions,
                )

                st.subheader("Demo Risk Assessment")

                risk = result["risk_score"]

                decision = result["decision"]

                st.metric(
                    "Risk Score",
                    f"{risk}/100"
                )

                if decision == "High Risk":

                    st.error(f"⚠️ {decision}")

                elif decision == "Needs Review":

                    st.warning(f"⚠️ {decision}")

                else:

                    st.success(f"✅ {decision}")

                st.write(
                    "Transaction ID:",
                    result["transaction_id"]
                )

                st.write(
                    "Transaction Amount:",
                    f"₹{float(amount):,.2f}"
                )

                st.write(
                    "Sender:",
                    sender.strip()
                )

                st.write(
                    "Receiver:",
                    receiver.strip()
                )

                st.subheader("Risk Factors")

                if result["reasons"]:

                    for reason in result["reasons"]:

                        st.write(f"- {reason}")

                else:

                    st.write(
                        "No configured risk factors were selected."
                    )

                st.divider()

                st.subheader("Blockchain Audit Record")

                st.write(
                    "Block Index:",
                    result["block_index"]
                )

                st.write("Blockchain Hash:")

                st.code(result["block_hash"])

                st.success(
                    "Transaction saved successfully and linked "
                    "to its blockchain audit block."
                )

            except Exception as error:

                st.error(
                    f"Transaction processing failed: {error}"
                )

    st.caption(
        "Rule-based demonstration score only. "
        "Not a production fraud prediction."
    )


# ============================================================
# TRANSACTIONS
# ============================================================

elif page == "Transactions":

    st.header("Transaction History")

    selected_mode = st.selectbox(
        "Filter by mode",
        [
            "All",
            "dataset",
            "india_demo",
        ],
    )

    mode = (
        None
        if selected_mode == "All"
        else selected_mode
    )

    transactions = get_transactions(mode)

    if transactions.empty:

        st.info("No transactions found.")

    else:

        st.dataframe(
            transactions,
            width="stretch",
            hide_index=True,
        )

        st.download_button(
            "Download Transactions CSV",
            data=transactions.to_csv(index=False),
            file_name="proofledger_transactions.csv",
            mime="text/csv",
        )


# ============================================================
# FRAUD ALERTS
# ============================================================

elif page == "Fraud Alerts":

    st.header("🚨 Fraud Alerts Center")

    st.caption(
        "Monitor transactions flagged by the existing "
        "fraud detection and India Demo systems."
    )

    # Generate missing alerts without duplicating existing ones.
    try:

        new_alerts = generate_fraud_alerts()

        if new_alerts > 0:

            st.success(
                f"{new_alerts} new alert(s) generated."
            )

    except Exception as error:

        st.error(
            f"Could not generate alerts: {error}"
        )

        st.stop()

    # Fetch all alerts for summary metrics.
    all_alerts = fetch_fraud_alerts()

    alerts_df = pd.DataFrame(
        [dict(alert) for alert in all_alerts]
    )

    if alerts_df.empty:

        st.info(
            "No fraud alerts are available yet."
        )

    else:

        # ----------------------------------------------------
        # ALERT SUMMARY
        # ----------------------------------------------------

        total_alerts = len(alerts_df)

        open_count = (
            alerts_df["status"] == "Open"
        ).sum()

        reviewed_count = (
            alerts_df["status"] == "Reviewed"
        ).sum()

        high_count = (
            alerts_df["severity"] == "High"
        ).sum()

        demo_count = (
            alerts_df["severity"] == "Demo"
        ).sum()

        st.subheader("Alert Overview")

        col1, col2, col3, col4, col5 = st.columns(5)

        col1.metric(
            "Total Alerts",
            total_alerts
        )

        col2.metric(
            "Open",
            int(open_count)
        )

        col3.metric(
            "Reviewed",
            int(reviewed_count)
        )

        col4.metric(
            "High Severity",
            int(high_count)
        )

        col5.metric(
            "Demo Alerts",
            int(demo_count)
        )

        st.divider()

        # ----------------------------------------------------
        # FILTERS
        # ----------------------------------------------------

        st.subheader("Filter Alerts")

        col1, col2, col3 = st.columns(3)

        with col1:

            status_filter = st.selectbox(
                "Alert Status",
                [
                    "All",
                    "Open",
                    "Reviewed",
                ],
                key="alert_status_filter",
            )

        with col2:

            mode_filter = st.selectbox(
                "Transaction Mode",
                [
                    "All",
                    "dataset",
                    "india_demo",
                ],
                key="alert_mode_filter",
            )

        with col3:

            severity_filter = st.selectbox(
                "Severity",
                [
                    "All",
                    "High",
                    "Demo",
                ],
                key="alert_severity_filter",
            )

        search_text = st.text_input(
            "Search by transaction ID or sender",
            placeholder="Enter transaction ID or sender name...",
        )

        # ----------------------------------------------------
        # APPLY FILTERS
        # ----------------------------------------------------

        filtered = alerts_df.copy()

        if status_filter != "All":

            filtered = filtered[
                filtered["status"] == status_filter
            ]

        if mode_filter != "All":

            filtered = filtered[
                filtered["mode"] == mode_filter
            ]

        if severity_filter != "All":

            filtered = filtered[
                filtered["severity"] == severity_filter
            ]

        if search_text.strip():

            search_value = search_text.strip().lower()

            matches = (
                filtered["transaction_id"]
                .astype(str)
                .str.contains(search_value, case=False)
                |
                filtered["sender"]
                .fillna("")
                .astype(str)
                .str.lower()
                .str.contains(search_value, regex=False)
            )

            filtered = filtered[matches]

        st.divider()

        # ----------------------------------------------------
        # ALERT TABLE
        # ----------------------------------------------------

        st.subheader("Alert Records")

        st.write(
            f"Showing {len(filtered)} of {total_alerts} alerts."
        )

        if filtered.empty:

            st.info(
                "No alerts match your selected filters."
            )

        else:

            display_columns = [
                "id",
                "transaction_id",
                "sender",
                "receiver",
                "amount",
                "mode",
                "severity",
                "message",
                "status",
                "created_at",
            ]

            st.dataframe(
                filtered[display_columns],
                width="stretch",
                hide_index=True,
            )

            st.download_button(
                "Download Filtered Alerts CSV",
                data=filtered.to_csv(index=False),
                file_name="proofledger_fraud_alerts.csv",
                mime="text/csv",
            )

            # ------------------------------------------------
            # INDIVIDUAL ALERT DETAILS
            # ------------------------------------------------

            st.divider()

            st.subheader("Review Individual Alerts")

            for _, alert in filtered.iterrows():

                alert_id = int(alert["id"])

                transaction_id = int(
                    alert["transaction_id"]
                )

                severity = alert["severity"]

                status = alert["status"]

                heading = (
                    f"Alert #{alert_id} | "
                    f"Transaction #{transaction_id} | "
                    f"{severity} | {status}"
                )

                with st.expander(heading):

                    col1, col2 = st.columns(2)

                    col1.write(
                        "**Sender:**",
                        alert["sender"]
                    )

                    col2.write(
                        "**Receiver:**",
                        alert["receiver"]
                    )

                    col1.write(
                        "**Detection Mode:**",
                        alert["mode"]
                    )

                    col2.write(
                        "**Amount:**",
                        (
                            f"₹{float(alert['amount']):,.2f}"
                            if alert["mode"] == "india_demo"
                            else f"{float(alert['amount']):,.2f} dataset units"
                        )
                    )

                    col1.write(
                        "**Severity:**",
                        severity
                    )

                    col2.write(
                        "**Status:**",
                        status
                    )

                    st.write(
                        "**Alert Explanation:**",
                        alert["message"]
                    )

                    st.write(
                        "**Created At:**",
                        alert["created_at"]
                    )

                    st.write("**Blockchain Audit Reference**")

                    if pd.notna(alert["block_index"]):

                        st.write(
                            "Block Index:",
                            int(alert["block_index"])
                        )

                        st.code(
                            str(alert["block_hash"])
                        )

                    else:

                        st.info(
                            "No blockchain block reference "
                            "is linked to this transaction."
                        )

                    if status == "Open":

                        if st.button(
                            "Mark as Reviewed",
                            key=f"review_alert_{alert_id}",
                            type="primary",
                        ):

                            try:

                                updated = update_fraud_alert_status(
                                    alert_id,
                                    "Reviewed"
                                )

                                if updated == 1:

                                    st.success(
                                        f"Alert #{alert_id} marked as reviewed."
                                    )

                                    st.rerun()

                                else:

                                    st.warning(
                                        "Alert status was not changed."
                                    )

                            except Exception as error:

                                st.error(
                                    f"Could not update alert: {error}"
                                )

                    else:

                        if st.button(
                            "Reopen Alert",
                            key=f"reopen_alert_{alert_id}",
                        ):

                            try:

                                updated = update_fraud_alert_status(
                                    alert_id,
                                    "Open"
                                )

                                if updated == 1:

                                    st.success(
                                        f"Alert #{alert_id} reopened."
                                    )

                                    st.rerun()

                                else:

                                    st.warning(
                                        "Alert status was not changed."
                                    )

                            except Exception as error:

                                st.error(
                                    f"Could not reopen alert: {error}"
                                )

        st.caption(
            "High = flagged by the benchmark dataset model. "
            "Demo = flagged by the India Demo rule-based system. "
            "These classifications are not equivalent."
        )


# ============================================================
# BLOCKCHAIN LEDGER
# ============================================================

elif page == "Blockchain Ledger":

    st.header("Blockchain Audit Ledger")

    ledger = get_ledger()

    if ledger.empty:

        st.info("No ledger blocks available.")

    else:

        st.metric(
            "Total Blocks",
            len(ledger)
        )

        st.dataframe(
            ledger,
            width="stretch",
            hide_index=True,
        )

    if blockchain.is_chain_valid():

        st.success(
            "Blockchain integrity verified."
        )

    else:

        st.error(
            "Blockchain integrity check failed."
        )

    st.subheader("Full Blockchain")

    st.json(
        blockchain.get_chain()
    )


# ============================================================
# MODEL PERFORMANCE
# ============================================================

elif page == "Model Performance":

    st.header("Machine Learning Model Performance")

    metrics = load_metrics()

    if not metrics:

        st.warning(
            "Model metrics file not found or empty."
        )

    else:

        st.json(metrics)

    st.info(
        "The trained model uses the anonymized credit-card "
        "benchmark dataset. Its results should not be interpreted "
        "as validated performance on Indian banking transactions."
    )


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "ProofLedger AI | Academic Fraud Detection and Audit Demonstration"
)
