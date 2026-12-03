
import sqlite3
from pathlib import Path
from backend.risk_engine import investigate_transaction

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"


def evaluate():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    tp = fp = fn = tn = 0

    cursor = conn.execute("SELECT * FROM transactions")

    for row in cursor:
        tx = dict(row)
        actual = tx["isFraud"] == 1

        result = investigate_transaction(tx)
        predicted = result["risk_level"] == "High"

        if actual and predicted:
            tp += 1
        elif not actual and predicted:
            fp += 1
        elif actual and not predicted:
            fn += 1
        else:
            tn += 1

    conn.close()

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    print("\n===== Updated Risk Engine Evaluation =====")
    print(f"TP: {tp:,}")
    print(f"FP: {fp:,}")
    print(f"FN: {fn:,}")
    print(f"TN: {tn:,}")

    print(f"\nPrecision: {precision * 100:.2f}%")
    print(f"Recall: {recall * 100:.2f}%")
    print(f"F1 Score: {f1 * 100:.2f}%")


if __name__ == "__main__":
    evaluate()
