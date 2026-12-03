
import sqlite3
from pathlib import Path
from backend.risk_engine import investigate_transaction

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

RULES = [
    "High transaction amount",
    "Large transfer transaction",
    "Sender balance inconsistency",
    "Sender balance reduced to zero",
]


def evaluate_rules():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    stats = {
        rule: {
            "total": 0,
            "fraud": 0,
            "normal": 0
        }
        for rule in RULES
    }

    cursor = conn.execute("SELECT * FROM transactions")

    for row in cursor:
        transaction = dict(row)
        actual_fraud = transaction["isFraud"] == 1

        result = investigate_transaction(transaction)

        for rule in result["triggered_rules"]:
            stats[rule]["total"] += 1

            if actual_fraud:
                stats[rule]["fraud"] += 1
            else:
                stats[rule]["normal"] += 1

    conn.close()

    print("\n===== Rule-wise Performance Analysis =====")

    for rule, data in stats.items():
        total = data["total"]
        fraud = data["fraud"]
        normal = data["normal"]

        precision = (fraud / total * 100) if total else 0

        print(f"\nRule: {rule}")
        print(f"Total Triggered: {total:,}")
        print(f"Fraud-labelled: {fraud:,}")
        print(f"Normal-labelled: {normal:,}")
        print(f"Fraud-label Share: {precision:.2f}%")


if __name__ == "__main__":
    evaluate_rules()
