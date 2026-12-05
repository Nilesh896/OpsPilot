
import json
import logging
from contextlib import closing

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from backend.intent_engine import parse_intent
from backend.workflow_executor import (
    execute_workflow,
    execute_confirmed_workflow,
)
from backend.confirmation_manager import (
    initialize_confirmation_store,
    create_confirmation,
    hash_token,
)
from backend.audit_logger import (
    generate_workflow_id,
    initialize_audit_store,
    log_audit_event,
)


logger = logging.getLogger(__name__)


class IntelligenceRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=500
    )


class ConfirmationRequest(BaseModel):
    confirmation_token: str = Field(
        min_length=43,
        max_length=43
    )


def initialize_intelligence_tables(get_db):

    with closing(get_db()) as conn:
        initialize_confirmation_store(conn)
        initialize_audit_store(conn)


def record_event(
    conn,
    workflow_id,
    user,
    stage,
    response,
    action=None,
    parameters=None,
    required=False,
):

    try:
        log_audit_event(
            conn,
            workflow_id,
            user,
            stage,
            response,
            action=action,
            parameters=parameters,
        )

        return True

    except Exception:

        logger.exception("Workflow audit recording failed")

        if required:
            raise HTTPException(
                status_code=503,
                detail="Workflow audit service unavailable"
            )

        return False


def create_intelligence_router(get_db, require_roles):

    router = APIRouter(
        prefix="/api/intelligence",
        tags=["Intelligence"]
    )

    authorized_user = require_roles(
        "Analyst", "Manager", "Admin"
    )

    @router.post("/request")
    def process_request(
        request: IntelligenceRequest,
        current_user: dict = Depends(authorized_user),
    ):

        workflow_id = generate_workflow_id()

        intent = parse_intent(request.message)

        action = intent.get("action")
        parameters = intent.get("parameters", {})

        with closing(get_db()) as conn:

            # 1. Record incoming workflow request
            record_event(
                conn,
                workflow_id,
                current_user,
                "request",
                intent,
                required=True,
            )

            # 2. Handle ambiguous instructions
            if intent["status"] == "clarification_required":

                return {
                    **intent,
                    "workflow_id": workflow_id,
                    "executed": False,
                    "audit_recorded": True,
                }

            # 3. Validate and process operation
            response = execute_workflow(
                intent,
                current_user
            )

            # 4. Generate confirmation for write actions
            if response["status"] == "confirmation_required":

                response = create_confirmation(
                    conn,
                    intent,
                    current_user,
                    workflow_id=workflow_id,
                )

                record_event(
                    conn,
                    workflow_id,
                    current_user,
                    "confirmation",
                    response,
                    action=action,
                    parameters=parameters,
                    required=True,
                )

                return {
                    **response,
                    "workflow_id": workflow_id,
                    "audit_recorded": True,
                }

            # 5. Record read operation result
            audit_recorded = record_event(
                conn,
                workflow_id,
                current_user,
                "execution",
                response,
                action=action,
                parameters=parameters,
            )

            return {
                **response,
                "workflow_id": workflow_id,
                "audit_recorded": audit_recorded,
            }

    @router.post("/confirm")
    def confirm_request(
        request: ConfirmationRequest,
        current_user: dict = Depends(authorized_user),
    ):

        token = request.confirmation_token

        with closing(get_db()) as conn:

            # 1. Find the original server-stored workflow
            row = conn.execute("""
                SELECT intent_json
                FROM workflow_confirmations
                WHERE token_hash = ?
                  AND user_id = ?
            """, (
                hash_token(token),
                current_user["id"],
            )).fetchone()

            intent = json.loads(row[0]) if row else {}

            workflow_id = intent.get("workflow_id")
            action = intent.get("action")
            parameters = intent.get("parameters", {})

            # Reject tokens not issued through this API
            if not isinstance(workflow_id, str):

                workflow_id = generate_workflow_id()

                response = {
                    "status": "denied",
                    "executed": False,
                    "message": "Invalid confirmation request.",
                }

                audit_recorded = record_event(
                    conn,
                    workflow_id,
                    current_user,
                    "confirmation",
                    response,
                )

                return {
                    **response,
                    "workflow_id": workflow_id,
                    "audit_recorded": audit_recorded,
                }

            # 2. Record confirmation attempt before execution
            record_event(
                conn,
                workflow_id,
                current_user,
                "confirmation",
                {
                    "status": "ready",
                    "executed": False,
                },
                action=action,
                parameters=parameters,
                required=True,
            )

            # 3. Verify token, permissions and execute
            response = execute_confirmed_workflow(
                conn,
                token,
                current_user,
            )

            # 4. Record actual execution outcome
            audit_recorded = record_event(
                conn,
                workflow_id,
                current_user,
                "execution",
                response,
                action=action,
                parameters=parameters,
            )

            return {
                **response,
                "workflow_id": workflow_id,
                "audit_recorded": audit_recorded,
            }

    return router
