"""Offline regression tests; run with unittest or pytest."""
import random
import unittest
from unittest.mock import patch

from src.agents.evaluator_agent import EvaluatorAgent
from src.agents.planner_agent import PlannerAgent, CONTRACT
from src.agents.validation import validate_inputs_with_contract
from src.data.demo_cases import demo_transaction, demo_review, local_model_evidence
from src.data.transaction_broker import TransactionBroker
from src.reasoning.mcts import MCTSReasoner


class DemoTests(unittest.TestCase):
    def test_normal_and_suspicious(self):
        normal = demo_transaction("normal")
        suspicious = demo_transaction("suspicious")
        self.assertEqual(demo_review(normal)["decision"], "APPROVE")
        self.assertEqual(demo_review(suspicious)["decision"], "FLAG")
        self.assertEqual(len(demo_review(suspicious)["signals"]), 4)
        self.assertEqual(demo_review(suspicious), demo_review(suspicious))

    def test_case_isolation_and_contract(self):
        tx = demo_transaction("normal")
        tx["amount"] = 0
        self.assertEqual(demo_transaction("normal")["amount"], 42.50)
        for name in ("normal", "suspicious"):
            sample = demo_transaction(name)
            self.assertEqual(PlannerAgent().validate_inputs(sample), [])
            self.assertEqual(validate_inputs_with_contract(CONTRACT.input_schema, sample), [])

    def test_seeded_mcts_does_not_change_global_rng(self):
        state = random.getstate()
        first = MCTSReasoner(0.5, -0.2, 4, seed=42)
        second = MCTSReasoner(0.5, -0.2, 4, seed=42)
        self.assertEqual(first.search(), second.search())
        self.assertEqual(first.summary(), second.summary())
        self.assertEqual(state, random.getstate())

    def test_malformed_evaluator_output_requires_review(self):
        agent = EvaluatorAgent()
        valid = "DECISION: APPROVE\nCONFIDENCE: 0.8\nREASON: Normal purchase"
        self.assertEqual(agent._parse(valid, "FLAG")["decision"], "APPROVE")
        for raw in (
            "missing", valid + "\nUNCERTAIN_OUTPUT: invalid",
            valid.replace("0.8", "1.8"), valid.replace("0.8", "0..8"),
            valid.replace("APPROVE", "APPROVED"),
        ):
            self.assertEqual(agent._parse(raw, "BLOCK")["decision"], "FLAG")

    def test_memory_broker_round_trip(self):
        with patch("src.data.transaction_broker.REDIS_URL", "redis://unused"):
            broker = TransactionBroker(redis_url="")
            self.assertFalse(broker.enabled)
            self.assertEqual(broker.publish(demo_transaction("normal"))["source"], "memory")
            record = broker.take_next()
            self.assertEqual(record.transaction, demo_transaction("normal"))
            broker.ack(record.stream_id)

    def test_memory_ack_never_calls_redis(self):
        broker = TransactionBroker(redis_url="redis://unused")
        with patch.object(broker, "_get_client") as client:
            broker.ack("memory-test")
            client.assert_not_called()

    def test_local_model_evidence_calls_existing_models(self):
        # Mock only the model module imports: no model artifacts needed for this test.
        from types import ModuleType
        from unittest.mock import Mock
        import sys
        package = ModuleType("src.models")
        package.risk_model = Mock()
        package.risk_model.predict.return_value = 0.7
        package.fraud_model = Mock()
        package.fraud_model.predict.return_value = (-0.2, True)
        tx = demo_transaction("suspicious")
        with patch.dict(sys.modules, {"src.models": package}):
            first = local_model_evidence(tx)
            second = local_model_evidence(tx)
        self.assertEqual(first, second)
        self.assertEqual(first["risk_score"], 0.7)
        self.assertTrue(first["is_anomaly"])
        package.risk_model.predict.assert_called_with(tx)


if __name__ == "__main__":
    unittest.main()
