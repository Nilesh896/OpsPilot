
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

# Alternative scoring configurations
CONFIGS = {
    "Current": {
        "high_amount": 30,
        "large_transfer": 25,
        "balance_zero": 20,
    },
    "Experiment A": {
        "high_amount": 30,
        "large_transfer": 40,
        "balance_zero": 30,
    },
    "Experiment B": {
        "high_amount": 20,
        "large_transfer": 40,
        "balance_zero": 40,
    },
}

def calculate_score(tx, config):
    score = 0

    # Rule 1: High transaction amount
    if tx["amount"] >= 200000:
        score += config["high_amount"]

    # Rule 2: Large transfer
    if tx["type"] == "TRANSFER" and tx["amount"] >= 100000:
        score += config["large_transfer"]

    # Rule 3: Disabled

    # Rule 4: Sender balance reduced to zero
    if (
        tx["oldbalanceOrg"] > 0
        and tx["newbalanceOrig"] == 0
        and tx["amount"] >= tx["oldbalanceOrg"]
    ):
        score += config["balance_zero"]

    return min(score, 100)


def evaluate():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    results = {
        name: {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
        for name in CONFIGS
    }

    cursor = conn.execute("SELECT * FROM transactions")

    print("\n===== Scoring Experiment =====")
    print("Processing transactions...")

    for row in cursor:
        tx = dict(row)
        actual_fraud = tx["isFraud"] == 1

        for name, config in CONFIGS.items():
            score = calculate_score(tx, config)
            predicted_fraud = score >= 60

            metrics = results[name]

            if actual_fraud and predicted_fraud:
                metrics["TP"] += 1
            elif not actual_fraud and predicted_fraud:
                metrics["FP"] += 1
            elif actual_fraud and not predicted_fraud:
                metrics["FN"] += 1
            else:
                metrics["TN"] += 1

    conn.close()

    for name, metrics in results.items():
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

        print(f"\nConfiguration: {name}")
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
