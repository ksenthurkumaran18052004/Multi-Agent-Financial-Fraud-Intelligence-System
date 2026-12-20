import json
from types import SimpleNamespace
from unittest.mock import Mock

from src.agents.local_review import run_agents
from src.data.demo_cases import demo_transaction


def run(invalid=None):
    client = Mock()
    stages = []

    def answer(**kwargs):
        assert kwargs["model"] == "llama3.2:3b"
        contract = kwargs["response_format"]["json_schema"]
        if contract["name"] == "evaluator":
            data = {"decision": "BLOCK", "confidence": 0.8, "reason": "Check the merchant."}
        else:
            data = {k: f"{k} considers 9.2 times typical spend and a 0.9998 score."
                    for k in contract["schema"]["required"]}
        if contract["name"] == invalid:
            data = {}
        message = SimpleNamespace(content=json.dumps(data))
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")])

    client.chat.completions.create.side_effect = answer
    evidence = dict(risk_score=0.9998, anomaly_score=-0.1, is_anomaly=True, mcts_action="BLOCK")
    result = run_agents(demo_transaction("suspicious"), evidence, stages.append, client)
    return result, stages


def test_local_agents_with_mocked_chat():
    result, stages = run()
    assert len(stages) == 5
    assert result["decision"] == "BLOCK"
    assert len(result["agent_reasoning"]) == 5
    assert "0.9998" in result["agent_reasoning"]["risk"]
    assert result["rag_rules_matched"]


def test_invalid_output_stops_dependent_agents():
    for role, count in [("planner", 3), ("risk", 3), ("fraud", 3), ("insight", 4), ("evaluator", 5)]:
        result, stages = run(role)
        assert len(stages) == count
        assert result["decision"] == "FLAG"
        assert role in result["validation_errors"]
        assert role not in result["agent_reasoning"]
