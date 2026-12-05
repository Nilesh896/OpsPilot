
import math

from backend.intent_engine import SUPPORTED_ACTIONS, WRITE_ACTIONS


ALLOWED_ROLES = {"Analyst", "Manager", "Admin"}

STATUS_PERMISSIONS = {
    "Analyst": {"Reviewed", "Escalated"},
    "Manager": {"Reviewed", "Escalated", "Resolved"},
    "Admin": {"Pending", "Reviewed", "Escalated", "Resolved"},
}

TRANSACTION_TYPES = {
    "PAYMENT",
    "TRANSFER",
    "CASH_IN",
    "CASH_OUT",
    "DEBIT",
}


def reject(message):
    return {
        "valid": False,
        "message": message,
    }


def is_positive_integer(value):
    return type(value) is int and 0 < value <= 10**18 - 1


def validate_action(intent: dict, current_user: dict) -> dict:

    # 1. Verify authenticated user information
    if not isinstance(current_user, dict):
        return reject("Authentication required.")

    role = current_user.get("role")

    if role not in ALLOWED_ROLES:
        return reject("Invalid user role.")

    if current_user.get("is_active") not in (True, 1):
        return reject("Account is inactive.")

    if not is_positive_integer(current_user.get("id")):
        return reject("Invalid user identity.")

    # 2. Validate intent structure
    if not isinstance(intent, dict):
        return reject("Invalid intent structure.")

    if intent.get("status") != "ready":
        return reject("Instruction requires clarification.")

    action = intent.get("action")
    parameters = intent.get("parameters")

    # 3. Check supported action
    if not isinstance(action, str):
        return reject("Invalid action.")

    if action not in SUPPORTED_ACTIONS:
        return reject("Unsupported action.")

    if not isinstance(parameters, dict):
        return reject("Invalid parameters.")

    parameters = dict(parameters)

    # 4. Dashboard validation
    if action == "GET_DASHBOARD":
        if parameters:
            return reject("Unexpected dashboard parameters.")

    # 5. Transaction ID validation
    elif action in {
        "GET_TRANSACTION",
        "INVESTIGATE_TRANSACTION",
    }:
        if set(parameters) != {"transaction_id"}:
            return reject("Invalid transaction parameters.")

        if not is_positive_integer(
            parameters.get("transaction_id")
        ):
            return reject("Invalid transaction ID.")

    # 6. Search and history validation
    elif action in {
        "SEARCH_TRANSACTIONS",
        "GET_INVESTIGATION_HISTORY",
    }:
        if action == "SEARCH_TRANSACTIONS":
            allowed_parameters = {
                "limit",
                "offset",
                "transaction_type",
                "min_amount",
                "max_amount",
                "fraud_only",
                "search",
            }
        else:
            allowed_parameters = {
                "limit",
                "offset",
                "transaction_id",
            }

        if set(parameters) - allowed_parameters:
            return reject("Unexpected parameters.")

        limit = parameters.get("limit", 10)
        offset = parameters.get("offset", 0)

        if type(limit) is not int or not 1 <= limit <= 100:
            return reject("Limit must be between 1 and 100.")

        if type(offset) is not int or not 0 <= offset <= 10**7:
            return reject("Invalid offset.")

        parameters["limit"] = limit
        parameters["offset"] = offset

        if "transaction_id" in parameters:
            if not is_positive_integer(parameters["transaction_id"]):
                return reject("Invalid transaction ID.")

        if "transaction_type" in parameters:
            value = parameters["transaction_type"]

            if not isinstance(value, str) or value not in TRANSACTION_TYPES:
                return reject("Invalid transaction type.")

        for field in ("min_amount", "max_amount"):
            if field in parameters:
                value = parameters[field]

                if (
                    type(value) not in (int, float)
                    or not 0 <= value <= 10**12
                    or not math.isfinite(value)
                ):
                    return reject(f"Invalid {field}.")

        if (
            "min_amount" in parameters
            and "max_amount" in parameters
            and parameters["min_amount"] > parameters["max_amount"]
        ):
            return reject("Minimum amount exceeds maximum amount.")

        if "fraud_only" in parameters:
            if type(parameters["fraud_only"]) is not bool:
                return reject("Invalid fraud filter.")

        if "search" in parameters:
            search = parameters["search"]

            if not isinstance(search, str) or len(search) > 100:
                return reject("Invalid search value.")

    # 7. Investigation status permissions
    elif action == "UPDATE_INVESTIGATION_STATUS":

        if set(parameters) != {"investigation_id", "status"}:
            return reject("Invalid investigation parameters.")

        investigation_id = parameters.get("investigation_id")
        status = parameters.get("status")

        if not is_positive_integer(investigation_id):
            return reject("Invalid investigation ID.")

        if not isinstance(status, str):
            return reject("Invalid investigation status.")

        if status not in STATUS_PERMISSIONS["Admin"]:
            return reject("Unsupported investigation status.")

        if status not in STATUS_PERMISSIONS[role]:
            return reject(
                f"{role} does not have permission "
                f"to set status to {status}."
            )

    # 8. Return validated action
    return {
        "valid": True,
        "action": action,
        "parameters": parameters,
        "requires_confirmation": action in WRITE_ACTIONS,
        "message": "Action successfully validated.",
    }
