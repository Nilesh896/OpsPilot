
import json


def verify_result(action, parameters, result):
    from backend.main import get_db

    conn = get_db()

    try:
        if action == "INVESTIGATE_TRANSACTION":

            investigation_id = result.get("investigation_id")

            if investigation_id is None:
                return False

            row = conn.execute("""
                SELECT transaction_id, investigation_json
                FROM investigation_history
                WHERE id = ?
            """, (investigation_id,)).fetchone()

            if row is None:
                return False

            return (
                row["transaction_id"]
                == parameters["transaction_id"]
                and json.loads(row["investigation_json"])
                == result["investigation"]
            )

        elif action == "UPDATE_INVESTIGATION_STATUS":

            row = conn.execute("""
                SELECT status
                FROM investigation_history
                WHERE id = ?
            """, (parameters["investigation_id"],)).fetchone()

            return (
                row is not None
                and row["status"] == parameters["status"]
            )

        return False

    finally:
        conn.close()
