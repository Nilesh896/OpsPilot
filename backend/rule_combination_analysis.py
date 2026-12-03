
import sqlite3
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

def analyze():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    combinations = defaultdict(lambda: {
        "total": 0,
        "fraud": 0,
        "normal": 0
    })

    cursor = conn.execute("SELECT * FROM transactions")

    print("\n===== Rule Combination Analysis =====")
    print("Processing transactions...")

    for row in cursor:
        tx = dict(row)
        rules = []

        # Rule 1: High transaction amount
        if tx["amount"] >= 200000:
            rules.append("High Amount")

        # Rule 2: Large transfer
        if tx["type"] == "TRANSFER" and tx["amount"] >= 100000:
            rules.append("Large Transfer")

        # Rule 3: Disabled

        # Rule 4: Sender balance reduced to zero
        if (
            tx["oldbalanceOrg"] > 0
            and tx["newbalanceOrig"] == 0
            and tx["amount"] >= tx["oldbalanceOrg"]
        ):
            rules.append("Balance Reduced to Zero")

        # Ignore transactions that triggered no rules
        if not rules:
            continue

        key = " + ".join(rules)
        combinations[key]["total"] += 1

        if tx["isFraud"] == 1:
            combinations[key]["fraud"] += 1
        else:
            combinations[key]["normal"] += 1

    conn.close()

    print("\n===== Results =====")

    for name, data in sorted(
        combinations.items(),
        key=lambda item: item[1]["total"],
        reverse=True
    ):
        total = data["total"]
        fraud = data["fraud"]
        share = (fraud / total * 100) if total else 0

        print(f"\nCombination: {name}")
        print(f"Total Triggered: {total:,}")
        print(f"Fraud-labelled: {fraud:,}")
        print(f"Normal-labelled: {data['normal']:,}")
        print(f"Fraud-label Share: {share:.2f}%")

    print("\n===== Analysis Complete =====")


if __name__ == "__main__":
    analyze()
