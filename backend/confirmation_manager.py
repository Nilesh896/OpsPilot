
import hashlib
import json
import secrets
import time

from backend.action_validator import validate_action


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


def create_confirmation(
    conn, intent, current_user, *, workflow_id=None
):

    validation = validate_action(intent, current_user)

    if not validation["valid"]:
        return {
            "status": "denied",
            "message": validation["message"],
        }

    if not validation["requires_confirmation"]:
        return {
            "status": "not_required",
            "message": "This action does not require confirmation.",
        }

    token = secrets.token_urlsafe(32)
    now = int(time.time())
    expires_at = now + CONFIRMATION_EXPIRY_SECONDS

    # Store the validated action, not an editable client payload.
    stored_intent = {
        "status": "ready",
        "action": validation["action"],
        "parameters": validation["parameters"],
    }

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

    return {
        "status": "confirmation_required",
        "confirmation_token": token,
        "action": validation["action"],
        "parameters": validation["parameters"],
        "expires_in": CONFIRMATION_EXPIRY_SECONDS,
        "executed": False,
        "message": "Please confirm this operation.",
    }


def consume_confirmation(conn, token, current_user):

    if (
        not isinstance(token, str)
        or len(token) != 43
        or not isinstance(current_user, dict)
        or type(current_user.get("id")) is not int
    ):
        return {
            "status": "denied",
            "message": "Invalid confirmation request.",
        }

    token_hash = hash_token(token)
    now = int(time.time())

    with conn:

        # Atomically claim a valid, unused token.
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
            return {
                "status": "denied",
                "message": (
                    "Confirmation is invalid, expired, "
                    "already used, or belongs to another user."
                ),
            }

        row = conn.execute("""
            SELECT intent_json
            FROM workflow_confirmations
            WHERE token_hash = ?
        """, (token_hash,)).fetchone()

        intent = json.loads(row[0])

    # Revalidate using the current authenticated user's role.
    validation = validate_action(intent, current_user)

    if not validation["valid"]:
        return {
            "status": "denied",
            "message": validation["message"],
        }

    if not validation["requires_confirmation"]:
        return {
            "status": "denied",
            "message": "Invalid confirmation action.",
        }

    return {
        "status": "confirmed",
        "intent": intent,
        "executed": False,
        "message": "Confirmation successfully verified.",
    }
