
import json
import re
import uuid
from datetime import datetime, timezone

from backend.intent_engine import SUPPORTED_ACTIONS


ALLOWED_STAGES = {
    "request",
    "confirmation",
    "execution",
    "step_start",
    "step_execution",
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
    "partial_failure",
    "skipped",
}


def generate_workflow_id():
    return str(uuid.uuid4())


def initialize_audit_store(conn):

    with conn:

        # Create table for fresh installations.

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
                created_at TEXT NOT NULL,
                step_id TEXT DEFAULT NULL
            )
        """)

        # Safely migrate existing installations.
        # Existing audit records are preserved.

        columns = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(workflow_audit_logs)"
            ).fetchall()
        }

        if "step_id" not in columns:

            conn.execute("""
                ALTER TABLE workflow_audit_logs
                ADD COLUMN step_id TEXT DEFAULT NULL
            """)

        # Existing indexes

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_workflow
            ON workflow_audit_logs(workflow_id)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_user
            ON workflow_audit_logs(user_id)
        """)

        # New index for individual workflow steps.

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_workflow_step
            ON workflow_audit_logs(workflow_id, step_id)
        """)


def normalize_flag(value):

    if type(value) is bool:
        return int(value)

    return None


def sanitize_parameters(parameters):

    if not isinstance(parameters, dict):
        return {}

    safe_parameters = {}

    # Store only explicitly permitted identifiers.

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
    *,
    step_id=None,
):

    # 1. Validate audit stage.

    if stage not in ALLOWED_STAGES:
        raise ValueError("Invalid audit stage")

    # 2. Validate execution outcome.

    outcome = response.get("status")

    if outcome not in ALLOWED_OUTCOMES:
        raise ValueError("Invalid audit outcome")

    # 3. Validate individual step identity.

    if step_id is not None:

        if (
            not isinstance(step_id, str)
            or not re.fullmatch(
                r"[a-z][a-z0-9_]{0,39}",
                step_id,
            )
        ):
            raise ValueError("Invalid audit step ID")

    if stage in {"step_start", "step_execution"}:

        if step_id is None:
            raise ValueError(
                "Step audit events require a step ID"
            )

    # 4. Extract supported action.

    if action is None:
        action = response.get("action")

    if (
        not isinstance(action, str)
        or action not in SUPPORTED_ACTIONS
    ):
        action = None

    # 5. Sanitize parameters.

    if parameters is None:
        parameters = response.get("parameters", {})

    safe_parameters = sanitize_parameters(parameters)

    # 6. Extract optional error information.

    error_code = response.get("error_code")

    if type(error_code) is not int:
        error_code = None

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    # 7. Persist immutable audit event.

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
                created_at,
                step_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            step_id,
        ))

        return cursor.lastrowid
