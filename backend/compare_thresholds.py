
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

THRESHOLDS = [200000, 300000, 500000]


def investigate_with_threshold(transaction, amount_threshold):
    score = 0

    amount = transaction["amount"]
    transaction_type = transaction["type"]
    old_balance = transaction["oldbalanceOrg"]
    new_balance = transaction["newbalanceOrig"]

    # Rule 1: High transaction amount
    if amount >= amount_threshold:
        score += 30

    # Rule 2: Large transfer
    if transaction_type == "TRANSFER" and amount >= 100000:
        score += 25

    # Rule 3: Sender balance inconsistency
    # Disabled, same as current risk_engine.py

    # Rule 4: Sender balance reduced to zero
    if old_balance > 0 and new_balance == 0 and amount >= old_balance:
        score += 20

    return score >= 60


def evaluate():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    results = {
        threshold: {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
        for threshold in THRESHOLDS
    }

    cursor = conn.execute("SELECT * FROM transactions")

    print("\n===== Combined Threshold Comparison =====")
    print("Processing transactions...")

    for row in cursor:
        transaction = dict(row)
        actual_fraud = transaction["isFraud"] == 1

        for threshold in THRESHOLDS:
            predicted_fraud = investigate_with_threshold(
                transaction, threshold
            )

            metrics = results[threshold]

            if actual_fraud and predicted_fraud:
                metrics["TP"] += 1
            elif not actual_fraud and predicted_fraud:
                metrics["FP"] += 1
            elif actual_fraud and not predicted_fraud:
                metrics["FN"] += 1
            else:
                metrics["TN"] += 1

    conn.close()

    for threshold, metrics in results.items():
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

        print(f"\nAmount Threshold: {threshold:,}")
        print(f"TP: {tp:,}")
        print(f"FP: {fp:,}")
        print(f"FN: {fn:,}")
        print(f"TN: {tn:,}")
        print(f"Precision: {precision * 100:.2f}%")
        print(f"Recall: {recall * 100:.2f}%")
        print(f"F1 Score: {f1 * 100:.2f}%")
        print(f"Total Alerts: {tp + fp:,}")

    print("\n===== Evaluation Complete =====")


if __name__ == "__main__":
    evaluate()
