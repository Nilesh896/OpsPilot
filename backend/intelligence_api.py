
import json
import logging
from contextlib import closing

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.intent_engine import parse_intent
from backend.workflow_planner import plan_workflow

from backend.workflow_executor import (
    execute_workflow,
    execute_confirmed_workflow,
    execute_plan,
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
        max_length=500,
    )


class ConfirmationRequest(BaseModel):
    confirmation_token: str = Field(
        min_length=43,
        max_length=43,
    )


def initialize_intelligence_tables(get_db):

    with closing(get_db()) as conn:
        initialize_confirmation_store(conn)
        initialize_audit_store(conn)


# ==========================================================
# Persistent workflow auditing
# ==========================================================


def record_event(
    conn,
    workflow_id,
    user,
    stage,
    response,
    action=None,
    parameters=None,
    required=False,
    *,
    step_id=None,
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
            step_id=step_id,
        )

        return True

    except Exception:

        logger.exception(
            "Workflow audit recording failed"
        )

        if required:

            raise HTTPException(
                status_code=503,
                detail="Workflow audit service unavailable",
            )

        return False


# ==========================================================
# Individual workflow step auditing
# ==========================================================


def create_step_auditor(conn, workflow_id, current_user):

    def audit_step(stage, event):

        parameters = dict(
            event.get("parameters") or {}
        )

        # Preserve the newly generated investigation ID
        # for verified investigation creation events.

        if (
            stage == "step_execution"
            and event.get("action")
                == "INVESTIGATE_TRANSACTION"
            and event.get("status") == "success"
            and event.get("verified") is True
        ):

            result = event.get("result")

            if isinstance(result, dict):

                investigation_id = result.get(
                    "investigation_id"
                )

                if (
                    type(investigation_id) is int
                    and 0 < investigation_id < 10**18
                ):
                    parameters["investigation_id"] = (
                        investigation_id
                    )

        return record_event(
            conn,
            workflow_id,
            current_user,
            stage,
            event,
            action=event.get("action"),
            parameters=parameters,
            step_id=event.get("step_id"),
        )

    return audit_step


# ==========================================================
# Final workflow response
# ==========================================================


def finalize_response(
    conn,
    workflow_id,
    current_user,
    response,
    action=None,
    parameters=None,
):

    overall_audit_recorded = record_event(
        conn,
        workflow_id,
        current_user,
        "execution",
        response,
        action=action,
        parameters=parameters,
    )

    # Overall audit success must not hide missing
    # individual step audit records.

    audit_recorded = (
        overall_audit_recorded
        and response.get("step_audit_recorded") is not False
    )

    return {
        **response,
        "workflow_id": workflow_id,
        "audit_recorded": audit_recorded,
    }


# ==========================================================
# Intelligence API routes
# ==========================================================


def create_intelligence_router(get_db, require_roles):

    router = APIRouter(
        prefix="/api/intelligence",
        tags=["Intelligence"],
    )

    authorized_user = require_roles(
        "Analyst",
        "Manager",
        "Admin",
    )

    # ======================================================
    # Process user instructions
    # ======================================================

    @router.post("/request")
    def process_request(
        request: IntelligenceRequest,
        current_user: dict = Depends(authorized_user),
    ):

        workflow_id = generate_workflow_id()

        # 1. Identify compound or single-action intent.

        plan = plan_workflow(request.message)

        if plan is not None:
            intent = plan
        else:
            intent = parse_intent(request.message)

        action = intent.get("action")
        parameters = intent.get("parameters", {})

        with closing(get_db()) as conn:

            # 2. Persist the incoming workflow request.

            record_event(
                conn,
                workflow_id,
                current_user,
                "request",
                intent,
                required=True,
            )

            # 3. Handle ambiguous instructions.

            if intent["status"] == "clarification_required":

                return {
                    **intent,
                    "workflow_id": workflow_id,
                    "executed": False,
                    "audit_recorded": True,
                }

            # 4. Process compound workflows.

            if intent.get("kind") == "workflow_plan":

                audit_callback = create_step_auditor(
                    conn,
                    workflow_id,
                    current_user,
                )

                response = execute_plan(
                    intent,
                    current_user,
                    audit_step=audit_callback,
                )

            # 5. Preserve existing single-action execution.

            else:

                response = execute_workflow(
                    intent,
                    current_user,
                )

            # 6. Generate approval for write operations.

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

            # 7. Persist final execution outcome.

            return finalize_response(
                conn,
                workflow_id,
                current_user,
                response,
                action=action,
                parameters=parameters,
            )

    # ======================================================
    # Confirm and execute approved operations
    # ======================================================

    @router.post("/confirm")
    def confirm_request(
        request: ConfirmationRequest,
        current_user: dict = Depends(authorized_user),
    ):

        token = request.confirmation_token

        with closing(get_db()) as conn:

            # 1. Retrieve server-stored workflow.

            row = conn.execute("""
                SELECT intent_json
                FROM workflow_confirmations
                WHERE token_hash = ?
                  AND user_id = ?
            """, (
                hash_token(token),
                current_user["id"],
            )).fetchone()

            try:

                intent = json.loads(row[0]) if row else {}

                if not isinstance(intent, dict):
                    intent = {}

            except (TypeError, ValueError):

                intent = {}

            workflow_id = intent.get("workflow_id")
            action = intent.get("action")
            parameters = intent.get("parameters", {})

            # 2. Reject tokens not issued through this API.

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

            # 3. Record confirmation attempt.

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

            # 4. Create persistent step-level auditor.

            audit_callback = create_step_auditor(
                conn,
                workflow_id,
                current_user,
            )

            # 5. Verify token and execute approved workflow.

            response = execute_confirmed_workflow(
                conn,
                token,
                current_user,
                audit_step=audit_callback,
            )

            # 6. Record complete execution outcome.

            return finalize_response(
                conn,
                workflow_id,
                current_user,
                response,
                action=action,
                parameters=parameters,
            )


    # ======================================================
    # Read authenticated user's audit history
    # ======================================================

    @router.get("/audit/history")
    def get_audit_history(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0, le=1000000),
        current_user: dict = Depends(authorized_user),
    ):

        with closing(get_db()) as conn:

            total = conn.execute("""
                SELECT COUNT(*)
                FROM workflow_audit_logs
                WHERE user_id = ?
            """, (
                current_user["id"],
            )).fetchone()[0]

            cursor = conn.execute("""
                SELECT
                    id,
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
                FROM workflow_audit_logs
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ? OFFSET ?
            """, (
                current_user["id"],
                limit,
                offset,
            ))

            columns = [
                column[0]
                for column in cursor.description
            ]

            events = []

            for row in cursor.fetchall():

                event = dict(zip(columns, row))

                event["parameters"] = json.loads(
                    event.pop("parameters_json")
                )

                for field in ("executed", "verified"):

                    if event[field] is not None:
                        event[field] = bool(event[field])

                events.append(event)

            return {
                "total": total,
                "count": len(events),
                "limit": limit,
                "offset": offset,
                "events": events,
            }

    # ======================================================
    # Read complete audit trail for a specific workflow
    # ======================================================

    @router.get("/audit/history/{workflow_id}")
    def get_workflow_audit_history(
        workflow_id: UUID,
        limit: int = Query(default=100, ge=1, le=100),
        offset: int = Query(default=0, ge=0, le=1000000),
        current_user: dict = Depends(authorized_user),
    ):

        workflow_reference = str(workflow_id)

        with closing(get_db()) as conn:

            total = conn.execute("""
                SELECT COUNT(*)
                FROM workflow_audit_logs
                WHERE workflow_id = ?
                  AND user_id = ?
            """, (
                workflow_reference,
                current_user["id"],
            )).fetchone()[0]

            # Do not reveal whether another user's
            # workflow exists.

            if total == 0:

                raise HTTPException(
                    status_code=404,
                    detail="Workflow audit trail not found.",
                )

            cursor = conn.execute("""
                SELECT
                    id,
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
                FROM workflow_audit_logs
                WHERE workflow_id = ?
                  AND user_id = ?
                ORDER BY id ASC
                LIMIT ? OFFSET ?
            """, (
                workflow_reference,
                current_user["id"],
                limit,
                offset,
            ))

            columns = [
                column[0]
                for column in cursor.description
            ]

            events = []

            for row in cursor.fetchall():

                event = dict(zip(columns, row))

                event["parameters"] = json.loads(
                    event.pop("parameters_json")
                )

                for field in ("executed", "verified"):

                    if event[field] is not None:
                        event[field] = bool(event[field])

                events.append(event)

            return {
                "workflow_id": workflow_reference,
                "total": total,
                "count": len(events),
                "limit": limit,
                "offset": offset,
                "events": events,
            }

    return router
