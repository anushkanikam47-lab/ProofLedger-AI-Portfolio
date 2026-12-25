
import sqlite3
import json
from pathlib import Path


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent
DB_NAME = PROJECT_DIR / "data" / "fraud_detection.db"


def create_connection():
    """Create a SQLite database connection."""
    DB_NAME.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_NAME, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    return conn


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

def create_table():
    """Create and safely migrate the main database tables."""

    conn = create_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT,
                receiver TEXT,
                amount REAL,
                fraud_prediction INTEGER
            )
        """)

        columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(transactions)"
            ).fetchall()
        }

        if "mode" not in columns:
            conn.execute("""
                ALTER TABLE transactions
                ADD COLUMN mode TEXT NOT NULL DEFAULT 'dataset'
            """)

        if "block_index" not in columns:
            conn.execute("""
                ALTER TABLE transactions
                ADD COLUMN block_index INTEGER
            """)

        if "block_hash" not in columns:
            conn.execute("""
                ALTER TABLE transactions
                ADD COLUMN block_hash TEXT
            """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS ledger_blocks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                block_index INTEGER UNIQUE NOT NULL,
                timestamp TEXT NOT NULL,
                data TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                block_hash TEXT NOT NULL UNIQUE
            )
        """)

        conn.commit()

    finally:
        conn.close()


# ============================================================
# TRANSACTION OPERATIONS
# ============================================================

def insert_transaction(
    sender,
    receiver,
    amount,
    fraud_prediction,
    mode="dataset"
):
    """Insert a new transaction."""

    if mode not in ("dataset", "india_demo"):
        raise ValueError("Invalid transaction mode.")

    conn = create_connection()

    try:
        cursor = conn.execute("""
            INSERT INTO transactions (
                sender,
                receiver,
                amount,
                fraud_prediction,
                mode
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            sender,
            receiver,
            float(amount),
            int(fraud_prediction),
            mode
        ))

        conn.commit()
        return cursor.lastrowid

    finally:
        conn.close()


def link_transaction_to_block(
    transaction_id,
    block_index,
    block_hash
):
    """Link a transaction to its blockchain audit block."""

    conn = create_connection()

    try:
        cursor = conn.execute("""
            UPDATE transactions
            SET block_index = ?,
                block_hash = ?
            WHERE id = ?
        """, (
            int(block_index),
            str(block_hash),
            int(transaction_id)
        ))

        if cursor.rowcount != 1:
            raise ValueError(
                f"Transaction ID {transaction_id} was not found."
            )

        conn.commit()

    finally:
        conn.close()


def fetch_transactions(mode=None):
    """Fetch all transactions or filter by transaction mode."""

    conn = create_connection()

    try:
        if mode is None:
            return conn.execute("""
                SELECT *
                FROM transactions
                ORDER BY id DESC
            """).fetchall()

        if mode not in ("dataset", "india_demo"):
            raise ValueError("Invalid transaction mode.")

        return conn.execute("""
            SELECT *
            FROM transactions
            WHERE mode = ?
            ORDER BY id DESC
        """, (mode,)).fetchall()

    finally:
        conn.close()


# ============================================================
# BLOCKCHAIN LEDGER OPERATIONS
# ============================================================

def insert_ledger_block(block):
    """Persist a blockchain block."""

    conn = create_connection()

    try:
        conn.execute("""
            INSERT INTO ledger_blocks (
                block_index,
                timestamp,
                data,
                previous_hash,
                block_hash
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            block["index"],
            block["timestamp"],
            json.dumps(block["data"], sort_keys=True),
            block["previous_hash"],
            block["hash"]
        ))

        conn.commit()

    finally:
        conn.close()


def fetch_ledger_blocks():
    """Fetch all blockchain blocks in order."""

    conn = create_connection()

    try:
        return conn.execute("""
            SELECT
                block_index,
                timestamp,
                data,
                previous_hash,
                block_hash
            FROM ledger_blocks
            ORDER BY block_index ASC
        """).fetchall()

    finally:
        conn.close()


# ============================================================
# FRAUD ALERT DATABASE
# ============================================================

def create_alerts_table():
    """Create the persistent fraud alerts table."""

    conn = create_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS fraud_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                transaction_id INTEGER NOT NULL UNIQUE,

                severity TEXT NOT NULL,

                message TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'Open',

                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (transaction_id)
                    REFERENCES transactions(id)
            )
        """)

        conn.commit()

    finally:
        conn.close()


def generate_fraud_alerts():
    """
    Generate alerts for transactions flagged by the
    existing fraud detection or India Demo system.

    Dataset Mode:
        High severity.

    India Demo Mode:
        Demo severity, clearly identifying rule-based results.
    """

    create_alerts_table()

    conn = create_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR IGNORE INTO fraud_alerts (
                transaction_id,
                severity,
                message
            )

            SELECT
                id,

                CASE
                    WHEN mode = 'india_demo'
                    THEN 'Demo'
                    ELSE 'High'
                END,

                CASE
                    WHEN mode = 'india_demo'
                    THEN
                        'Flagged by India Demo rule-based risk assessment'

                    ELSE
                        'Transaction flagged by dataset fraud detection model'
                END

            FROM transactions

            WHERE fraud_prediction = 1
        """)

        created_count = cursor.rowcount

        # Keep previously generated India Demo alerts
        # correctly labelled as demonstrations.
        cursor.execute("""
            UPDATE fraud_alerts

            SET
                severity = 'Demo',
                message =
                    'Flagged by India Demo rule-based risk assessment'

            WHERE transaction_id IN (
                SELECT id
                FROM transactions
                WHERE mode = 'india_demo'
            )
        """)

        # Ensure dataset alerts retain their model-based label.
        cursor.execute("""
            UPDATE fraud_alerts

            SET
                severity = 'High',
                message =
                    'Transaction flagged by dataset fraud detection model'

            WHERE transaction_id IN (
                SELECT id
                FROM transactions
                WHERE mode = 'dataset'
            )
        """)

        conn.commit()

        return created_count

    finally:
        conn.close()


def fetch_fraud_alerts(status=None, mode=None):
    """
    Fetch fraud alerts with their related transaction details.

    Optional filters:
        status = 'Open' or 'Reviewed'
        mode = 'dataset' or 'india_demo'
    """

    if status is not None and status not in ("Open", "Reviewed"):
        raise ValueError("Invalid alert status.")

    if mode is not None and mode not in ("dataset", "india_demo"):
        raise ValueError("Invalid transaction mode.")

    create_alerts_table()

    conn = create_connection()

    try:
        query = """
            SELECT
                a.id,
                a.transaction_id,
                t.sender,
                t.receiver,
                t.amount,
                t.mode,
                a.severity,
                a.message,
                a.status,
                a.created_at,
                t.block_index,
                t.block_hash

            FROM fraud_alerts a

            JOIN transactions t
                ON a.transaction_id = t.id

            WHERE 1 = 1
        """

        parameters = []

        if status is not None:
            query += " AND a.status = ?"
            parameters.append(status)

        if mode is not None:
            query += " AND t.mode = ?"
            parameters.append(mode)

        query += " ORDER BY a.created_at DESC, a.id DESC"

        return conn.execute(
            query,
            parameters
        ).fetchall()

    finally:
        conn.close()


def update_fraud_alert_status(alert_id, new_status):
    """Update an alert's review status."""

    if new_status not in ("Open", "Reviewed"):
        raise ValueError(
            "Status must be Open or Reviewed."
        )

    conn = create_connection()

    try:
        cursor = conn.execute("""
            UPDATE fraud_alerts

            SET status = ?

            WHERE id = ?
        """, (
            new_status,
            int(alert_id)
        ))

        conn.commit()

        return cursor.rowcount

    finally:
        conn.close()


# ============================================================
# INITIALIZE DATABASE TABLES
# ============================================================

create_table()
create_alerts_table()
