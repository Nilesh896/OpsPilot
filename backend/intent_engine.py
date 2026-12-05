
import re
from decimal import Decimal


SUPPORTED_ACTIONS = frozenset({
    "GET_DASHBOARD",
    "SEARCH_TRANSACTIONS",
    "GET_TRANSACTION",
    "INVESTIGATE_TRANSACTION",
    "GET_INVESTIGATION_HISTORY",
    "UPDATE_INVESTIGATION_STATUS",
})

WRITE_ACTIONS = frozenset({
    "INVESTIGATE_TRANSACTION",
    "UPDATE_INVESTIGATION_STATUS",
})

TRANSACTION_TYPES = {
    "payment": "PAYMENT",
    "payments": "PAYMENT",
    "transfer": "TRANSFER",
    "transfers": "TRANSFER",
    "cash in": "CASH_IN",
    "cash out": "CASH_OUT",
    "debit": "DEBIT",
    "debits": "DEBIT",
}

ID_PATTERN = r"[1-9][0-9]{0,17}"

ID_REF = rf"(?:id\s+)?#?\s*({ID_PATTERN})"

CATEGORY = (
    r"transactions|payments?|transfers?"
    r"|cash in|cash out|debits?"
)

AMOUNT_PATTERN = (
    r"(?:[0-9]{1,12}"
    r"|[0-9]{1,3}(?:,[0-9]{3}){1,3}"
    r"|[0-9]{1,2}(?:,[0-9]{2}){1,4},[0-9]{3})"
    r"(?:\.[0-9]{1,2})?"
    r"(?: (?:lakhs?|crores?|thousand))?"
)

DASHBOARD_COMMANDS = {
    "show dashboard",
    "show me dashboard",
    "show the dashboard",
    "show transaction statistics",
    "show me transaction statistics",
    "show transaction summary",
    "give me a financial overview",
    "show financial overview",
    "show me the dashboard",
    "get dashboard",
    "view dashboard",
    "open dashboard",
}

HISTORY_COMMANDS = {
    "show investigation history",
    "show previous investigations",
    "show investigations",
    "show me previous investigations",
    "show me investigation history",
    "show me the investigation history",
    "get investigation history",
    "view investigation history",
    "list investigations",
    "list previous investigations",
}


def build_intent(action, parameters=None):

    if action not in SUPPORTED_ACTIONS:
        raise ValueError("Unsupported action")

    return {
        "status": "ready",
        "action": action,
        "parameters": parameters or {},
        "requires_confirmation": action in WRITE_ACTIONS,
    }


def clarification(message):

    return {
        "status": "clarification_required",
        "action": None,
        "parameters": {},
        "requires_confirmation": False,
        "message": message,
    }


def normalize(message):

    text = " ".join(
        message.strip().casefold().split()
    ).rstrip(".!?").rstrip()

    # Remove supported polite prefixes
    text = re.sub(
        r"^(?:can you|could you|would you)\s+",
        "",
        text
    )

    text = re.sub(
        r"^please\s+",
        "",
        text
    )

    # Remove polite suffix
    return re.sub(
        r",?\s+please$",
        "",
        text
    ).rstrip()


def parse_amount(text):

    parts = text.split()

    amount = Decimal(
        parts[0].replace(",", "")
    )

    multipliers = {
        "thousand": 1000,
        "lakh": 100000,
        "lakhs": 100000,
        "crore": 10000000,
        "crores": 10000000,
    }

    if len(parts) == 2:
        amount *= multipliers[parts[1]]

    # Preserve the existing maximum amount range
    if amount > Decimal("999999999999.99"):
        return None

    return float(amount)


def parse_intent(message: str) -> dict:

    # 1. Input validation

    if not isinstance(message, str):
        return clarification(
            "Please enter a valid instruction."
        )

    if len(message) > 500:
        return clarification(
            "Please enter a shorter instruction."
        )

    text = normalize(message)

    if not text:
        return clarification(
            "Please enter an instruction."
        )

    # 2. Dashboard summary

    if text in DASHBOARD_COMMANDS:
        return build_intent("GET_DASHBOARD")

    # 3. Investigation history

    if text in HISTORY_COMMANDS:
        return build_intent(
            "GET_INVESTIGATION_HISTORY",
            {
                "limit": 10,
                "offset": 0,
            }
        )

    # 4. Investigate a specific transaction

    risk_prefix = (
        r"(?:investigate "
        r"|(?:analy[sz]e|assess|check) "
        r"(?:the )?risk of )"
    )

    match = re.fullmatch(
        rf"{risk_prefix}(?:the )?transaction {ID_REF}",
        text
    )

    if match:
        return build_intent(
            "INVESTIGATE_TRANSACTION",
            {
                "transaction_id": int(match.group(1))
            }
        )

    # 5. Retrieve transaction details

    read_prefix = (
        r"(?:show|get|view|fetch|display|retrieve) "
        r"(?:me )?"
        r"(?:(?:the )?details (?:of|for) )?"
    )

    match = re.fullmatch(
        rf"{read_prefix}(?:the )?transaction {ID_REF}",
        text
    )

    if match:
        return build_intent(
            "GET_TRANSACTION",
            {
                "transaction_id": int(match.group(1))
            }
        )

    # 6. Explicit investigation status update

    match = re.fullmatch(
        rf"(?:mark|set) investigation {ID_REF} "
        r"(?:as|to) "
        r"(pending|reviewed|escalated|resolved)",
        text
    )

    if match:
        return build_intent(
            "UPDATE_INVESTIGATION_STATUS",
            {
                "investigation_id": int(match.group(1)),
                "status": match.group(2).capitalize(),
            }
        )

    # 7. Short investigation status commands

    match = re.fullmatch(
        rf"(resolve|escalate) investigation {ID_REF}",
        text
    )

    if match:

        status_mapping = {
            "resolve": "Resolved",
            "escalate": "Escalated",
        }

        return build_intent(
            "UPDATE_INVESTIGATION_STATUS",
            {
                "investigation_id": int(match.group(2)),
                "status": status_mapping[match.group(1)],
            }
        )

    # 8. Flexible transaction search

    search_prefix = (
        r"(?:show|find|list|search(?: for)?|get|display) "
        r"(?:me )?"
    )

    match = re.fullmatch(
        rf"{search_prefix}({CATEGORY})"
        r"(?: (?:of at least"
        r"|at least"
        r"|with amount at least"
        r"|with amount of at least"
        r"|greater than or equal to) "
        rf"({AMOUNT_PATTERN}))?",
        text
    )

    if match:

        category, raw_amount = match.groups()

        parameters = {
            "limit": 10,
            "offset": 0,
        }

        if category in TRANSACTION_TYPES:
            parameters["transaction_type"] = (
                TRANSACTION_TYPES[category]
            )

        if raw_amount is not None:

            amount = parse_amount(raw_amount)

            if amount is None:
                return clarification(
                    "Please enter a smaller amount."
                )

            parameters["min_amount"] = amount

        return build_intent(
            "SEARCH_TRANSACTIONS",
            parameters
        )

    # 9. Unsupported exclusive amount filters

    if re.fullmatch(
        rf"{search_prefix}({CATEGORY}) "
        r"(?:above|over|more than|greater than) "
        rf"({AMOUNT_PATTERN})",
        text
    ):
        return clarification(
            "Strictly greater-than filtering is not supported. "
            "Use an at-least amount if an inclusive filter "
            "is acceptable."
        )

    # 10. Missing transaction ID

    if re.fullmatch(
        rf"(?:{risk_prefix}|{read_prefix})"
        r"(?:the )?transaction(?: id)?",
        text
    ):
        return clarification(
            "Please specify the transaction ID."
        )

    # 11. Missing investigation information

    if re.fullmatch(
        r"(?:resolve|review|escalate|mark|set) "
        r"investigation(?: id)?",
        text
    ):
        return clarification(
            "Please specify the investigation ID "
            "and requested status."
        )

    # 12. Unsupported or ambiguous instructions

    return clarification(
        "I could not identify a supported action. "
        "Please provide a specific transaction, "
        "investigation, or dashboard instruction."
    )
