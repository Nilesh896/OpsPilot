
import json
import uuid
from datetime import datetime, timezone

from backend.intent_engine import SUPPORTED_ACTIONS


ALLOWED_STAGES = {
    "request",
    "confirmation",
    "execution",
}

ALLOWED_OUTCOMES = {
    "ready",
    "success",
    "denied",
    "failed",
    "confirmation_required",
    "confirmed",
    "clarification_required",
    "execution_uncertain",
    "cancelled",
}


def generate_workflow_id():
    return str(uuid.uuid4())


def initialize_audit_store(conn):

    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS workflow_audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                workflow_id TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                user_role TEXT NOT NULL,
                action TEXT,
                parameters_json TEXT NOT NULL,
                stage TEXT NOT NULL,
                outcome TEXT NOT NULL,
                executed INTEGER,
                verified INTEGER,
                error_code INTEGER,
                created_at TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_workflow
            ON workflow_audit_logs(workflow_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_user
            ON workflow_audit_logs(user_id)
        """)


def normalize_flag(value):

    if type(value) is bool:
        return int(value)

    return None


def sanitize_parameters(parameters):

    if not isinstance(parameters, dict):
        return {}

    safe_parameters = {}

    for key in ("transaction_id", "investigation_id"):
        value = parameters.get(key)

        if type(value) is int and 0 < value < 10**18:
            safe_parameters[key] = value

    status = parameters.get("status")

    if isinstance(status, str) and status in {
        "Pending",
        "Reviewed",
        "Escalated",
        "Resolved",
    }:
        safe_parameters["status"] = status

    return safe_parameters


def log_audit_event(
    conn,
    workflow_id,
    current_user,
    stage,
    response,
    action=None,
    parameters=None,
):

    if stage not in ALLOWED_STAGES:
        raise ValueError("Invalid audit stage")

    outcome = response.get("status")

    if outcome not in ALLOWED_OUTCOMES:
        raise ValueError("Invalid audit outcome")

    if action is None:
        action = response.get("action")

    if action not in SUPPORTED_ACTIONS:
        action = None

    if parameters is None:
        parameters = response.get("parameters", {})

    safe_parameters = sanitize_parameters(parameters)

    error_code = response.get("error_code")

    if type(error_code) is not int:
        error_code = None

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    with conn:
        cursor = conn.execute("""
            INSERT INTO workflow_audit_logs (
                workflow_id,
                user_id,
                user_role,
                action,
                parameters_json,
                stage,
                outcome,
                executed,
                verified,
                error_code,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            workflow_id,
            current_user["id"],
            current_user["role"],
            action,
            json.dumps(safe_parameters),
            stage,
            outcome,
            normalize_flag(response.get("executed")),
            normalize_flag(response.get("verified")),
            error_code,
            created_at,
        ))

        return cursor.lastrowid
