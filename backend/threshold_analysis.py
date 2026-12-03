
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

THRESHOLDS = [50000, 100000, 150000, 200000, 300000, 500000]

def analyze():
    conn = sqlite3.connect(DB_PATH)

    print("\n===== Amount Threshold Analysis =====")

    for threshold in THRESHOLDS:
        result = conn.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN isFraud = 1 THEN 1 ELSE 0 END) AS fraud
            FROM transactions
            WHERE amount >= ?
        """, (threshold,)).fetchone()

        total, fraud = result
        fraud = fraud or 0
        normal = total - fraud

        precision = (fraud / total * 100) if total else 0

        print(f"\nThreshold: {threshold:,}")
        print(f"Total Triggered: {total:,}")
        print(f"Fraud-labelled: {fraud:,}")
        print(f"Normal-labelled: {normal:,}")
        print(f"Fraud-label Share: {precision:.2f}%")

    conn.close()


if __name__ == "__main__":
    analyze()
