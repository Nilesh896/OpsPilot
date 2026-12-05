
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
    conn, confirmation_token, current_user
):
    from fastapi import HTTPException
    from backend.confirmation_manager import consume_confirmation
    from backend.result_verifier import verify_result
    from backend import main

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

    # 2. Retrieve original intent
    intent = confirmation["intent"]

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
