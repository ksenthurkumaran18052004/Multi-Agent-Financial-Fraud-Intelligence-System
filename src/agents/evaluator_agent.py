"""
Evaluator agent — final decision maker: APPROVE / FLAG / BLOCK.
"""

import sys
import re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.agents.base_agent import BaseAgent, AgentContract, DeterminismConfig

SYSTEM = """You are the final decision authority for transaction fraud review at a bank.
Based on all the evidence provided, you must output EXACTLY this format and nothing else:

DECISION: <APPROVE|FLAG|BLOCK>
CONFIDENCE: <0.0-1.0>
REASON: <one sentence explaining the decision>

Rules:
- APPROVE: low risk, normal transaction, confidence ≥ 0.7
- FLAG: uncertain, needs human review, medium risk
- BLOCK: clear fraud signals, high risk, protect the customer
Do not add any other text."""

CONTRACT = AgentContract(
    agent_name="evaluator",
    version="1.0.0",
    schema_version="1.0.0",
    role="Final transaction decision authority",
    objective="Produce deterministic approve/flag/block decision with calibrated confidence.",
    instructions="Follow the output template exactly and justify decision in one sentence.",
    skills=("decision arbitration", "evidence weighting", "risk governance"),
    tools=("risk_score", "anomaly_score", "mcts_action", "insight_narrative"),
    constraints=(
        "Output must match DECISION/CONFIDENCE/REASON template exactly.",
        "DECISION must be one of APPROVE, FLAG, BLOCK.",
        "CONFIDENCE must be numeric in [0,1].",
    ),
    input_schema={
        "transaction_fields": "dict",
        "risk_score": "float",
        "anomaly_score": "float",
        "is_anomaly": "bool",
        "mcts_action": "string",
        "insight": "string",
    },
    output_schema={
        "DECISION": "APPROVE|FLAG|BLOCK",
        "CONFIDENCE": "float 0.0-1.0",
        "REASON": "one sentence",
    },
)


def _validate_evaluator_output(output: str) -> list[str]:
    match = re.fullmatch(
        r"DECISION:[ \t]*(APPROVE|FLAG|BLOCK)[ \t]*\r?\n"
        r"CONFIDENCE:[ \t]*([0-9]+(?:\.[0-9]+)?|\.[0-9]+)[ \t]*\r?\n"
        r"REASON:[ \t]*(\S[^\r\n]*)", output.strip(), re.IGNORECASE
    )
    if not match:
        return ["Expected exactly DECISION, CONFIDENCE and REASON fields."]
    confidence = float(match.group(2))
    if not 0 <= confidence <= 1:
        return ["CONFIDENCE must be in [0, 1]."]
    return []


class EvaluatorAgent(BaseAgent):
    def __init__(self):
        super().__init__(
            name="Evaluator",
            contract=CONTRACT,
            determinism=DeterminismConfig(temperature=0.0, top_p=1.0, max_retries=2, timeout_s=30.0),
        )

    def _prompt(self, tx, risk_score, anomaly_score, is_anomaly, mcts_action, insight) -> str:
        return f"""Transaction summary:
- Amount: ${tx.get('amount', 0):.2f}, merchant: {tx.get('merchant_type', 'unknown')}
- Location: {tx.get('location', 'unknown')}, home city: {bool(tx.get('is_home_city', 1))}
- Hour: {tx.get('hour', 12)}:00, late night: {bool(tx.get('is_late_night', 0))}

Scores:
- ML Risk Score: {risk_score:.3f} (0=safe, 1=fraud)
- Anomaly Score: {anomaly_score:.4f} (below -0.2 = anomalous)
- Is Statistical Anomaly: {is_anomaly}
- MCTS Recommended Action: {mcts_action}

Full analysis:
{insight}

Make the final decision."""

    def decide(self, tx, risk_score, anomaly_score, is_anomaly, mcts_action, insight) -> dict:
        raw = self.run(
            self._prompt(tx, risk_score, anomaly_score, is_anomaly, mcts_action, insight),
            SYSTEM,
            max_tokens=180,
            output_validator=_validate_evaluator_output,
        )
        return self._parse(raw, mcts_action)

    def decide_stream(self, tx, risk_score, anomaly_score, is_anomaly, mcts_action, insight):
        return self.run_stream(
            self._prompt(tx, risk_score, anomaly_score, is_anomaly, mcts_action, insight),
            SYSTEM,
            max_tokens=180,
            output_validator=_validate_evaluator_output,
        )

    def _parse(self, raw: str, fallback_action: str) -> dict:
        if _validate_evaluator_output(raw):
            return {
                "decision": "FLAG", "confidence": 0.0,
                "reason": "Evaluator output was non-compliant; human review required.",
            }
        lines = raw.strip().splitlines()
        return {
            "decision": lines[0].split(":", 1)[1].strip().upper(),
            "confidence": float(lines[1].split(":", 1)[1].strip()),
            "reason": lines[2].split(":", 1)[1].strip(),
        }
