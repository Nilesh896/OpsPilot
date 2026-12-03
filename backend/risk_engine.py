

def investigate_transaction(transaction):
    score = 0
    triggered_rules = []

    amount = transaction["amount"]
    transaction_type = transaction["type"]

    old_balance = transaction["oldbalanceOrg"]
    new_balance = transaction["newbalanceOrig"]

    # Rule 1: High transaction amount
    if amount >= 200000:
        score += 30
        triggered_rules.append("High transaction amount")

    # Rule 2: Large transfer
    if transaction_type == "TRANSFER" and amount >= 100000:
        score += 25
        triggered_rules.append("Large transfer transaction")

    # # Rule 3: Sender balance inconsistency
    # if abs((old_balance - amount) - new_balance) > 0.01:
    #     score += 25
    #     triggered_rules.append("Sender balance inconsistency")

    # Rule 4: Entire balance transferred
    if old_balance > 0 and new_balance == 0 and amount >= old_balance:
        score += 20
        triggered_rules.append("Sender balance reduced to zero")

    score = min(score, 100)

    if score >= 60:
        risk_level = "High"
        recommendation = "Review"
    elif score >= 30:
        risk_level = "Medium"
        recommendation = "Monitor"
    else:
        risk_level = "Low"
        recommendation = "Monitor"

    return {
        "risk_score": score,
        "risk_level": risk_level,
        "triggered_rules": triggered_rules,
        "recommendation": recommendation
    }
