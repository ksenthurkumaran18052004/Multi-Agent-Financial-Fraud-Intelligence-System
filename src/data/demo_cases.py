"""Repeatable synthetic demo fixtures and transparent, offline review rules.

This is a walkthrough baseline, not a trained classifier or a substitute for
the LLM evaluator. No external services, randomness, or customer data.
"""

_CASES = {
    "normal": {
        "transaction_id": "demo-normal", "user_id": "demo-user",
        "timestamp": "2026-12-14T11:00:00", "amount": 42.50,
        "merchant_type": "grocery", "location": "New York", "hour": 11,
        "day_of_week": 0, "is_weekend": 0, "is_home_city": 1,
        "is_known_merchant": 1, "is_late_night": 0, "amount_vs_avg": 0.9,
    },
    "suspicious": {
        "transaction_id": "demo-suspicious", "user_id": "demo-user",
        "timestamp": "2026-12-14T03:00:00", "amount": 950.00,
        "merchant_type": "electronics", "location": "Lagos", "hour": 3,
        "day_of_week": 0, "is_weekend": 0, "is_home_city": 0,
        "is_known_merchant": 0, "is_late_night": 1, "amount_vs_avg": 9.2,
    },
}

DEMO_SEED = 42


def demo_transaction(case: str) -> dict:
    """Return a fresh copy to prevent mutation across runs."""
    return dict(_CASES[case])


def review_signals(tx: dict) -> list[str]:
    """Illustrative features checked by the walkthrough (not vector retrieval)."""
    signals = []
    if tx["amount_vs_avg"] > 3:
        signals.append("Amount exceeds 3× typical spending")
    if not tx["is_home_city"]:
        signals.append("Location differs from customer's home city")
    if not tx["is_known_merchant"]:
        signals.append("Unfamiliar merchant")
    if tx["is_late_night"]:
        signals.append("Late-night purchase")
    return signals


def demo_review(tx: dict) -> dict:
    """A conservative deterministic baseline: flag any signal for review."""
    signals = review_signals(tx)
    return {
        "decision": "FLAG" if signals else "APPROVE",
        "signals": signals,
        "reason": (
            "Send for human review: " + "; ".join(signals) + "."
            if signals else "No illustrative review rules triggered."
        ),
    }


def local_model_evidence(tx: dict) -> dict:
    """Use the existing trained artifacts and seeded decision simulation.

    Rule count replaces vector retrieval only for this offline walkthrough;
    numbers are computed, never fixtures or fabricated scores.
    """
    from src.models import risk_model, fraud_model
    from src.reasoning.mcts import MCTSReasoner

    risk = risk_model.predict(tx)
    anomaly, is_anomaly = fraud_model.predict(tx)
    reasoner = MCTSReasoner(risk, anomaly, len(review_signals(tx)), seed=DEMO_SEED)
    action, simulations = reasoner.search()
    return {
        "risk_score": risk, "anomaly_score": anomaly,
        "is_anomaly": bool(is_anomaly), "mcts_action": action,
        "mcts_simulations": simulations, "mcts_summary": reasoner.summary(),
    }
