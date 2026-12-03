
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"


def inspect_dataset():
    conn = sqlite3.connect(DB_PATH)

    result = conn.execute("""
        SELECT
            MIN(step),
            MAX(step),
            COUNT(DISTINCT step),
            COUNT(*)
        FROM transactions
    """).fetchone()

    min_step, max_step, distinct_steps, total = result

    print("\n===== Dataset Time Range =====")
    print(f"Minimum Step: {min_step}")
    print(f"Maximum Step: {max_step}")
    print(f"Distinct Steps: {distinct_steps}")
    print(f"Total Transactions: {total:,}")

    print("\n===== Transaction Distribution =====")

    rows = conn.execute("""
        SELECT
            CASE
                WHEN step <= ? THEN 'Earlier 70%'
                ELSE 'Later 30%'
            END AS period,
            COUNT(*) AS total,
            SUM(isFraud) AS fraud
        FROM transactions
        WHERE step <= ? OR step > ?
        GROUP BY period
    """, (min_step + int((max_step - min_step) * 0.70),
          max_step,
          min_step + int((max_step - min_step) * 0.70)))

    for period, total_count, fraud_count in rows:
        print(f"\nPeriod: {period}")
        print(f"Transactions: {total_count:,}")
        print(f"Fraud-labelled: {fraud_count:,}")
        print(f"Normal-labelled: {total_count - fraud_count:,}")

    conn.close()


if __name__ == "__main__":
    inspect_dataset()
