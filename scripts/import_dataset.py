
import sqlite3
from pathlib import Path
import pandas as pd

# Project paths
ROOT = Path(__file__).resolve().parents[1]

CSV_PATH = ROOT / "data" / "raw" / "PS_20174392719_1491204439457_log.csv"
DB_PATH = ROOT / "data" / "opspilot.db"

# Columns required by OpsPilot
SELECTED_COLUMNS = [
    "step",
    "type",
    "amount",
    "nameOrig",
    "oldbalanceOrg",
    "newbalanceOrig",
    "nameDest",
    "oldbalanceDest",
    "newbalanceDest",
    "isFraud",
]

DTYPES = {
    "step": "int32",
    "type": "str",
    "amount": "float64",
    "nameOrig": "str",
    "oldbalanceOrg": "float64",
    "newbalanceOrig": "float64",
    "nameDest": "str",
    "oldbalanceDest": "float64",
    "newbalanceDest": "float64",
    "isFraud": "int8",
}

CHUNK_SIZE = 50_000

def import_dataset():
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {CSV_PATH}")

    print("Starting PaySim import...")
    print(f"Source: {CSV_PATH}")
    print(f"Database: {DB_PATH}")

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)

    try:
        # Fresh import: prevent duplicate records on reruns
        conn.execute("DROP TABLE IF EXISTS transactions")

        conn.execute("""
            CREATE TABLE transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                step INTEGER NOT NULL,
                type TEXT NOT NULL,
                amount REAL NOT NULL,
                nameOrig TEXT NOT NULL,
                oldbalanceOrg REAL,
                newbalanceOrig REAL,
                nameDest TEXT NOT NULL,
                oldbalanceDest REAL,
                newbalanceDest REAL,
                isFraud INTEGER NOT NULL
            )
        """)
        conn.commit()

        total_rows = 0

        reader = pd.read_csv(
            CSV_PATH,
            usecols=SELECTED_COLUMNS,
            dtype=DTYPES,
            chunksize=CHUNK_SIZE
        )

        for batch_number, chunk in enumerate(reader, start=1):
            if chunk.isnull().any().any():
                raise ValueError(
                    f"Missing values found in batch {batch_number}"
                )

            chunk.to_sql(
                "transactions",
                conn,
                if_exists="append",
                index=False,
                chunksize=5000
            )

            total_rows += len(chunk)

            print(
                f"Batch {batch_number} imported | "
                f"Total rows: {total_rows:,}"
            )

        # Add indexes after importing
        conn.execute(
            "CREATE INDEX idx_transactions_step ON transactions(step)"
        )
        conn.execute(
            "CREATE INDEX idx_transactions_type ON transactions(type)"
        )
        conn.execute(
            "CREATE INDEX idx_transactions_fraud ON transactions(isFraud)"
        )
        conn.execute(
            "CREATE INDEX idx_transactions_amount ON transactions(amount)"
        )

        conn.commit()

        fraud_count = conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE isFraud = 1"
        ).fetchone()[0]

        normal_count = conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE isFraud = 0"
        ).fetchone()[0]

        print("\n========== IMPORT COMPLETE ==========")
        print(f"Total transactions: {total_rows:,}")
        print(f"Fraud-labelled records: {fraud_count:,}")
        print(f"Non-fraud records: {normal_count:,}")
        print(f"Database saved at: {DB_PATH}")

    finally:
        conn.close()

if __name__ == "__main__":
    import_dataset()