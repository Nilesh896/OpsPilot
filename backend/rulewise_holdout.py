
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

SPLIT_STEP = 521


def analyze():
    conn = sqlite3.connect(DB_PATH)

    rules = {
        "High Amount": """
            amount >= 200000
        """,
        "Large Transfer": """
            type = 'TRANSFER' AND amount >= 100000
        """,
        "Balance Reduced to Zero": """
            oldbalanceOrg > 0
            AND newbalanceOrig = 0
            AND amount >= oldbalanceOrg
        """
    }

    print("\n===== Rule-wise Holdout Analysis =====")
    print(f"Holdout: Steps {SPLIT_STEP + 1} onwards")

    for name, condition in rules.items():
        query = f"""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN isFraud = 1 THEN 1 ELSE 0 END) AS fraud
            FROM transactions
            WHERE step > {SPLIT_STEP}
            AND ({condition})
        """

        total, fraud = conn.execute(query).fetchone()
        fraud = fraud or 0
        normal = total - fraud
        share = (fraud / total * 100) if total else 0

        print(f"\nRule: {name}")
        print(f"Total Triggered: {total:,}")
        print(f"Fraud-labelled: {fraud:,}")
        print(f"Normal-labelled: {normal:,}")
        print(f"Fraud-label Share: {share:.2f}%")

    conn.close()
    print("\n===== Analysis Complete =====")


if __name__ == "__main__":
    analyze()
