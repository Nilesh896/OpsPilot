
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

CUTOFFS = [40, 50, 60, 70]


def calculate_score(tx):
    score = 0

    # Rule 1: High transaction amount
    if tx["amount"] >= 200000:
        score += 30

    # Rule 2: Large transfer
    if tx["type"] == "TRANSFER" and tx["amount"] >= 100000:
        score += 25

    # Rule 3: Disabled

    # Rule 4: Sender balance reduced to zero
    if (
        tx["oldbalanceOrg"] > 0
        and tx["newbalanceOrig"] == 0
        and tx["amount"] >= tx["oldbalanceOrg"]
    ):
        score += 20

    return min(score, 100)


def evaluate():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    results = {
        cutoff: {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
        for cutoff in CUTOFFS
    }

    cursor = conn.execute("SELECT * FROM transactions")

    print("\n===== Risk Cutoff Experiment =====")
    print("Processing transactions...")

    for row in cursor:
        tx = dict(row)
        actual_fraud = tx["isFraud"] == 1
        score = calculate_score(tx)

        for cutoff in CUTOFFS:
            predicted_fraud = score >= cutoff
            metrics = results[cutoff]

            if actual_fraud and predicted_fraud:
                metrics["TP"] += 1
            elif not actual_fraud and predicted_fraud:
                metrics["FP"] += 1
            elif actual_fraud and not predicted_fraud:
                metrics["FN"] += 1
            else:
                metrics["TN"] += 1

    conn.close()

    for cutoff, metrics in results.items():
        tp = metrics["TP"]
        fp = metrics["FP"]
        fn = metrics["FN"]
        tn = metrics["TN"]

        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        print(f"\nCutoff: {cutoff}")
        print(f"TP: {tp:,}")
        print(f"FP: {fp:,}")
        print(f"FN: {fn:,}")
        print(f"TN: {tn:,}")
        print(f"Precision: {precision * 100:.2f}%")
        print(f"Recall: {recall * 100:.2f}%")
        print(f"F1 Score: {f1 * 100:.2f}%")
        print(f"Total Alerts: {tp + fp:,}")

    print("\n===== Experiment Complete =====")


if __name__ == "__main__":
    evaluate()
