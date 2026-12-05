from backend.action_validator import validate_action



def execute_workflow(intent: dict, current_user: dict) -> dict:
    import logging
    from fastapi import HTTPException

    logger = logging.getLogger(__name__)

    # 1. Validate action and permissions
    validation = validate_action(intent, current_user)

    if not validation["valid"]:
        return {
            "status": "denied",
            "message": validation["message"],
            "executed": False,
        }

    action = validation["action"]
    parameters = validation["parameters"]

    # 2. Require confirmation for write operations
    if validation["requires_confirmation"]:
        return {
            "status": "confirmation_required",
            "action": action,
            "parameters": parameters,
            "executed": False,
            "message": "This action requires confirmation.",
        }

    from backend import main

    # 3. Allowlisted read-only operations
    handlers = {
        "GET_DASHBOARD": main.get_dashboard,
        "SEARCH_TRANSACTIONS": main.get_transactions,
        "GET_TRANSACTION": main.get_transaction,
        "GET_INVESTIGATION_HISTORY":
            main.get_investigation_history,
    }

    handler = handlers.get(action)

    if handler is None:
        return {
            "status": "denied",
            "message": "Action is not enabled.",
            "executed": False,
        }

    # 4. Execute operation with error handling
    try:
        result = handler(
            current_user=current_user,
            **parameters
        )

        return {
            "status": "success",
            "action": action,
            "parameters": parameters,
            "executed": True,
            "result": result,
            "message": "Workflow executed successfully.",
        }

    except HTTPException as exc:

        return {
            "status": "failed",
            "action": action,
            "parameters": parameters,
            "executed": False,
            "error_code": exc.status_code,
            "message": str(exc.detail),
            "retry_allowed": False,
        }

    except Exception:

        logger.exception(
            "Read workflow failed: %s", action
        )

        return {
            "status": "failed",
            "action": action,
            "executed": False,
            "error_code": 500,
            "message": (
                "The operation could not be completed. "
                "Please try again later."
            ),
            "retry_allowed": True,
        }


def execute_confirmed_workflow(
    conn,
    confirmation_token,
    current_user,
    *,
    audit_step=None,
):
    from backend.confirmation_manager import consume_confirmation

    # 1. Verify confirmation token
    confirmation = consume_confirmation(
        conn,
        confirmation_token,
        current_user
    )

    if confirmation["status"] != "confirmed":
        return {
            "status": "denied",
            "executed": False,
            "message": confirmation["message"],
        }

    # 2. Retrieve original approved payload
    intent = confirmation["intent"]

    # Multi-step workflow
    if intent.get("kind") == "workflow_plan":
        return _execute_plan(
            intent,
            current_user,
            confirmed=True,
            audit_step=audit_step,
        )

    # Existing single-action workflow
    return _execute_write_action(
        intent,
        current_user,
    )


def _execute_write_action(intent, current_user):

    from fastapi import HTTPException
    from backend.result_verifier import verify_result
    from backend import main

    # 3. Revalidate permissions
    validation = validate_action(intent, current_user)
    if not validation["valid"]:
        return {
            "status": "denied",
            "executed": False,
            "message": validation["message"],
        }

    action = validation["action"]
    parameters = validation["parameters"]

    # 4. Allowlisted write operations
    handlers = {
        "INVESTIGATE_TRANSACTION": main.investigate,
        "UPDATE_INVESTIGATION_STATUS":
            main.update_investigation_status,
    }

    handler = handlers.get(action)

    if handler is None:
        return {
            "status": "denied",
            "executed": False,
            "message": "Write operation is not supported.",
        }

    # 5. Execute operation
    try:
        result = handler(
            current_user=current_user,
            **parameters
        )

    except HTTPException as exc:
        return {
            "status": "failed",
            "action": action,
            "executed": False,
            "verified": False,
            "message": str(exc.detail),
            "error_code": exc.status_code,
        }

    except Exception:
        return {
            "status": "execution_uncertain",
            "action": action,
            "executed": None,
            "verified": False,
            "message": (
                "Unexpected execution error. "
                "Verify the database state before retrying."
            ),
        }

    # 6. Independently verify database result
    try:
        verified = verify_result(
            action,
            parameters,
            result
        )
    except Exception:
        verified = False

    if not verified:
        return {
            "status": "execution_uncertain",
            "action": action,
            "parameters": parameters,
            "executed": None,
            "verified": False,
            "message": (
                "Operation returned a result, but the "
                "database state could not be verified. "
                "Check the current state before retrying."
            ),
        }

    # 7. Return verified success
    return {
        "status": "success",
        "action": action,
        "parameters": parameters,
        "executed": True,
        "verified": True,
        "result": result,
        "message": "Workflow executed and verified successfully.",
    }

# ==========================================================
# Multi-step workflow execution
# ==========================================================


def execute_plan(plan, current_user, *, audit_step=None):

    # Public entry point for unconfirmed plans.
    # Write operations cannot execute through this entry point.

    return _execute_plan(
        plan,
        current_user,
        confirmed=False,
        audit_step=audit_step,
    )


def _execute_plan(
    plan,
    current_user,
    *,
    confirmed=False,
    audit_step=None,
):

    import logging

    from backend.workflow_validator import validate_workflow
    from backend.parameter_resolver import resolve_step_parameters
    from backend.intent_engine import WRITE_ACTIONS

    logger = logging.getLogger(__name__)

    # 1. Validate the complete workflow before any execution.

    validation = validate_workflow(
        plan,
        current_user,
    )

    if not validation["valid"]:
        return {
            "kind": "workflow_plan",
            "status": "denied",
            "executed": False,
            "message": validation["message"],
            "failed_step": validation.get("step_id"),
            "step_results": [],
        }

    validated_plan = validation["plan"]
    steps = validated_plan["steps"]

    # 2. Prevent unconfirmed write workflows.

    if (
        validation["requires_confirmation"]
        and confirmed is not True
    ):
        return {
            "kind": "workflow_plan",
            "status": "confirmation_required",
            "plan": validated_plan,
            "executed": False,
            "step_results": [],
            "message": (
                "Please approve the complete workflow "
                "before execution."
            ),
        }

    # 3. Maintain server-side execution context.

    completed_steps = {}
    step_results = []

    stopped = False
    failed_step = None
    uncertain = False
    step_audit_recorded = True if audit_step is not None else None
    audit_failed_step = None

    def emit_audit(stage, event):
        nonlocal step_audit_recorded, audit_failed_step

        if audit_step is None:
            return True

        try:
            if audit_step(stage, event) is True:
                return True
        except Exception:
            logger.exception("Step-level audit recording failed.")

        step_audit_recorded = False
        if audit_failed_step is None:
            audit_failed_step = event.get("step_id")
        return False

    def record_outcome(event):
        step_results.append(event)
        return emit_audit("step_execution", event)

    # 4. Execute actions in validated order.

    for step in steps:

        step_id = step["step_id"]
        action = step["action"]

        # Stop remaining actions after any failure.

        if stopped:

            record_outcome({
                "step_id": step_id,
                "action": action,
                "parameters": step["parameters"],
                "status": "skipped",
                "executed": False,
                "message": (
                    "Skipped because an earlier step "
                    "did not complete successfully."
                ),
            })

            continue

        # 5. Resolve and validate runtime parameters.

        try:
            resolution = resolve_step_parameters(
                step,
                completed_steps,
                current_user,
            )

        except Exception:

            logger.exception(
                "Workflow parameter resolution failed."
            )

            resolution = {
                "valid": False,
                "message": (
                    "Runtime parameters could not be resolved."
                ),
            }

        if not resolution["valid"]:

            record_outcome({
                "step_id": step_id,
                "action": action,
                "parameters": step["parameters"],
                "status": "failed",
                "executed": False,
                "message": resolution["message"],
            })

            stopped = True
            failed_step = step_id

            continue

        intent = resolution["intent"]

        # Record the resolved action before calling an application handler.
        start_recorded = emit_audit(
            "step_start",
            {
                "step_id": step_id,
                "action": action,
                "parameters": intent["parameters"],
                "status": "ready",
                "executed": False,
            },
        )

        if not start_recorded:
            record_outcome({
                "step_id": step_id,
                "action": action,
                "parameters": intent["parameters"],
                "status": "failed",
                "executed": False,
                "error_code": 503,
                "message": (
                    "Action blocked because audit recording is unavailable."
                ),
            })
            stopped = True
            failed_step = step_id
            continue

        # 6. Dispatch read and approved write actions.

        try:

            if action in WRITE_ACTIONS:

                if confirmed is not True:

                    result = {
                        "status": "denied",
                        "executed": False,
                        "message": (
                            "Write action requires approval."
                        ),
                    }

                else:

                    result = _execute_write_action(
                        intent,
                        current_user,
                    )

            else:

                result = execute_workflow(
                    intent,
                    current_user,
                )

            if not isinstance(result, dict):
                raise ValueError("Invalid execution result")

        except Exception:

            logger.exception(
                "Workflow step execution failed: %s",
                action,
            )

            is_write = action in WRITE_ACTIONS

            result = {
                "status": (
                    "execution_uncertain"
                    if is_write
                    else "failed"
                ),
                "executed": None if is_write else False,
                "message": (
                    "The step could not be completed safely."
                ),
            }

        # 7. Record actual step outcome.

        step_result = {
            **result,
            "step_id": step_id,
            "action": action,
            "parameters": intent["parameters"],
        }

        successful = (
            step_result.get("status") == "success"
            and step_result.get("executed") is True
        )

        # Every successful write must be independently verified.

        if (
            successful
            and action in WRITE_ACTIONS
            and step_result.get("verified") is not True
        ):

            step_result.update({
                "status": "execution_uncertain",
                "executed": None,
                "verified": False,
                "message": (
                    "Write result could not be verified. "
                    "Check database state before retrying."
                ),
            })

            successful = False

        outcome_recorded = record_outcome(step_result)

        # 8. Make successful results available to dependent steps.

        if successful:

            completed_steps[step_id] = step_result

        else:

            stopped = True
            failed_step = step_id

            if (
                step_result.get("status")
                == "execution_uncertain"
                or step_result.get("executed") is None
            ):
                uncertain = True

        # Never misrepresent an executed action as unexecuted.
        if not outcome_recorded:
            stopped = True

    # 9. Calculate complete workflow outcome.

    completed_count = len(completed_steps)

    if uncertain:

        status = "execution_uncertain"
        executed = None

        message = (
            "A workflow step has an uncertain outcome. "
            "Remaining actions were stopped. "
            "Check database state before retrying."
        )

    elif completed_count == len(steps):

        status = "success"
        executed = True
        message = "All workflow steps completed successfully."

    elif stopped:

        status = (
            "partial_failure"
            if completed_count > 0
            else "failed"
        )

        executed = completed_count > 0

        message = (
            "Workflow stopped before all steps completed. "
            "Previously completed actions were not rolled back."
        )

    else:

        status = "failed"
        executed = False
        message = "Workflow could not be completed."

    if step_audit_recorded is False:
        message += " Step-level audit recording is incomplete."

    # 10. Report verification for write workflows.

    has_writes = any(
        step["action"] in WRITE_ACTIONS
        for step in steps
    )

    verified = (
        status == "success"
        and all(
            item.get("verified") is True
            for item in step_results
            if item["action"] in WRITE_ACTIONS
        )
    ) if has_writes else None

    # 11. Return structured execution timeline.

    return {
        "kind": "workflow_plan",
        "status": status,
        "plan": validated_plan,
        "executed": executed,
        "verified": verified,
        "step_count": len(steps),
        "completed_count": completed_count,
        "failed_step": failed_step,
        "step_results": step_results,
        "step_audit_recorded": step_audit_recorded,
        "audit_failed_step": audit_failed_step,
        "retry_allowed": (
            not has_writes
            and step_audit_recorded is not False
            and status in {"failed", "partial_failure"}
        ),
        "message": message,
    }
