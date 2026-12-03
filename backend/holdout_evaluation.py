
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "opspilot.db"

SPLIT_STEP = 521
CUTOFF = 60


def calculate_score(tx):
    score = 0

    if tx["amount"] >= 200000:
        score += 30

    if tx["type"] == "TRANSFER" and tx["amount"] >= 100000:
        score += 25

    # Rule 3 remains disabled

    if (
        tx["oldbalanceOrg"] > 0
        and tx["newbalanceOrig"] == 0
        and tx["amount"] >= tx["oldbalanceOrg"]
    ):
        score += 20

    return min(score, 100)


def evaluate_period(conn, period_name, condition):
    tp = fp = fn = tn = 0

    query = f"""
        SELECT *
        FROM transactions
        WHERE {condition}
    """

    cursor = conn.execute(query)

    for row in cursor:
        tx = dict(row)
        actual = tx["isFraud"] == 1
        predicted = calculate_score(tx) >= CUTOFF

        if actual and predicted:
            tp += 1
        elif not actual and predicted:
            fp += 1
        elif actual and not predicted:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    print(f"\n===== {period_name} =====")
    print(f"TP: {tp:,}")
    print(f"FP: {fp:,}")
    print(f"FN: {fn:,}")
    print(f"TN: {tn:,}")
    print(f"Precision: {precision * 100:.2f}%")
    print(f"Recall: {recall * 100:.2f}%")
    print(f"F1 Score: {f1 * 100:.2f}%")
    print(f"Total Alerts: {tp + fp:,}")


def evaluate():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    print("\n===== Temporal Holdout Evaluation =====")
    print(f"Split Step: {SPLIT_STEP}")
    print(f"Risk Cutoff: {CUTOFF}")

    evaluate_period(
        conn,
        "Earlier Period (Steps 1-521)",
        f"step <= {SPLIT_STEP}"
    )

    evaluate_period(
        conn,
        "Holdout Period (Steps 522-743)",
        f"step > {SPLIT_STEP}"
    )

    conn.close()
    print("\n===== Evaluation Complete =====")


if __name__ == "__main__":
    evaluate()
