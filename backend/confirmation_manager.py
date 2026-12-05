
import hashlib
import json
import secrets
import time

from backend.action_validator import validate_action
from backend.workflow_validator import validate_workflow


CONFIRMATION_EXPIRY_SECONDS = 300


def initialize_confirmation_store(conn):
    with conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS workflow_confirmations (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                intent_json TEXT NOT NULL,
                created_at INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                used_at INTEGER DEFAULT NULL
            )
        """)


def hash_token(token):
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


def denied(message):
    return {
        "status": "denied",
        "message": message,
    }


# Validate either a single action or a complete workflow.

def validate_confirmation_payload(payload, current_user):

    if not isinstance(payload, dict):
        return {
            "valid": False,
            "message": "Invalid confirmation payload.",
        }

    # Multi-step workflow validation

    if payload.get("kind") == "workflow_plan":

        validation = validate_workflow(
            payload,
            current_user
        )

        if not validation["valid"]:
            return {
                "valid": False,
                "message": validation["message"],
            }

        return {
            "valid": True,
            "payload": validation["plan"],
            "requires_confirmation":
                validation["requires_confirmation"],
        }

    # Existing single-action validation

    validation = validate_action(
        payload,
        current_user
    )

    if not validation["valid"]:
        return {
            "valid": False,
            "message": validation["message"],
        }

    return {
        "valid": True,
        "payload": {
            "status": "ready",
            "action": validation["action"],
            "parameters": validation["parameters"],
        },
        "requires_confirmation":
            validation["requires_confirmation"],
    }


def create_confirmation(
    conn, intent, current_user, *, workflow_id=None
):

    # 1. Validate the entire requested operation.

    validation = validate_confirmation_payload(
        intent,
        current_user
    )

    if not validation["valid"]:
        return denied(validation["message"])

    if not validation["requires_confirmation"]:
        return {
            "status": "not_required",
            "message": (
                "This operation does not require confirmation."
            ),
        }

    # 2. Generate a secure single-use token.

    token = secrets.token_urlsafe(32)

    now = int(time.time())

    expires_at = (
        now + CONFIRMATION_EXPIRY_SECONDS
    )

    # 3. Store only the validated server-side payload.

    stored_intent = validation["payload"]

    if workflow_id is not None:
        stored_intent["workflow_id"] = workflow_id

    with conn:

        conn.execute("""
            INSERT INTO workflow_confirmations (
                token_hash,
                user_id,
                intent_json,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            hash_token(token),
            current_user["id"],
            json.dumps(stored_intent),
            now,
            expires_at,
        ))

    # 4. Build confirmation response.

    response = {
        "status": "confirmation_required",
        "confirmation_token": token,
        "expires_in": CONFIRMATION_EXPIRY_SECONDS,
        "executed": False,
    }

    # Complete workflow preview

    if stored_intent.get("kind") == "workflow_plan":

        response.update({
            "kind": "workflow_plan",
            "plan": stored_intent,
            "message": (
                "Review and confirm the complete workflow."
            ),
        })

    # Existing single-action preview

    else:

        response.update({
            "action": stored_intent["action"],
            "parameters": stored_intent["parameters"],
            "message": "Please confirm this operation.",
        })

    return response


def consume_confirmation(conn, token, current_user):

    # 1. Validate confirmation request.

    if (
        not isinstance(token, str)
        or len(token) != 43
        or not isinstance(current_user, dict)
        or type(current_user.get("id")) is not int
    ):
        return denied("Invalid confirmation request.")

    token_hash = hash_token(token)
    now = int(time.time())

    # 2. Atomically claim a valid unused token.

    with conn:

        cursor = conn.execute("""
            UPDATE workflow_confirmations
            SET used_at = ?
            WHERE token_hash = ?
              AND user_id = ?
              AND expires_at > ?
              AND used_at IS NULL
        """, (
            now,
            token_hash,
            current_user["id"],
            now,
        ))

        if cursor.rowcount != 1:
            return denied(
                "Confirmation is invalid, expired, "
                "already used, or belongs to another user."
            )

        row = conn.execute("""
            SELECT intent_json
            FROM workflow_confirmations
            WHERE token_hash = ?
        """, (token_hash,)).fetchone()

    # 3. Retrieve the original approved payload.

    if row is None:
        return denied(
            "Stored confirmation could not be retrieved."
        )

    try:
        intent = json.loads(row[0])

    except (TypeError, ValueError):
        return denied(
            "Stored confirmation is invalid."
        )

    # 4. Revalidate current identity and permissions.

    validation = validate_confirmation_payload(
        intent,
        current_user
    )

    if not validation["valid"]:
        return denied(validation["message"])

    if not validation["requires_confirmation"]:
        return denied("Invalid confirmation operation.")

    # 5. Use the newly validated canonical payload.

    validated_intent = validation["payload"]

    # Preserve the server-generated audit reference.

    if "workflow_id" in intent:
        validated_intent["workflow_id"] = (
            intent["workflow_id"]
        )

    # 6. Return approved operation.
    # Confirmation itself does not execute any action.

    return {
        "status": "confirmed",
        "intent": validated_intent,
        "executed": False,
        "message": "Confirmation successfully verified.",
    }
