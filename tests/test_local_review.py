from types import SimpleNamespace
from unittest.mock import Mock

from src.agents.local_review import run_agents
from src.data.demo_cases import demo_transaction


def test_local_agents_with_mocked_chat():
    client = Mock()
    answers = ["- Check amount\n- Check location\n- Check hour",
               "The score is high. Check the amount.",
               "This is late. The amount is high. The merchant is unfamiliar.",
               "The purchase warrants review. The merchant is new. Check the amount. Verify the time.",
               "DECISION: BLOCK\nCONFIDENCE: 0.8\nREASON: Check the merchant."]
    client.chat.completions.create.side_effect = [
        SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=a))])
        for a in answers]
    evidence = dict(risk_score=0.9, anomaly_score=-0.1, is_anomaly=True, mcts_action="BLOCK")
    stages = []
    result = run_agents(demo_transaction("suspicious"), evidence, stages.append, client)
    assert len(stages) == 5
    assert result["decision"] == "BLOCK"
    assert len(result["agent_reasoning"]) == 5
    assert result["rag_rules_matched"]
    assert client.chat.completions.create.call_count == 5
    for call in client.chat.completions.create.call_args_list:
        assert call.kwargs["model"] == "llama3.2:3b"
