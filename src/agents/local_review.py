"""Run the existing five agent roles with one local Ollama model."""
from dataclasses import replace

from src.agents.planner_agent import PlannerAgent
from src.agents.risk_agent import RiskAgent
from src.agents.fraud_agent import FraudAgent
from src.agents.insight_agent import InsightAgent
from src.agents.evaluator_agent import EvaluatorAgent
from src.data.demo_cases import review_signals
from src.rag.knowledge_base import FRAUD_KNOWLEDGE


def retrieve_local(tx):
    """Rank the repository's rules by lexical similarity without embedding downloads."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    terms = [tx["merchant_type"], *review_signals(tx)]
    if not review_signals(tx):
        terms.append("normal pattern known merchant home city typical amount")
    docs = [r["category"].replace("_", " ") + " " + r["text"] for r in FRAUD_KNOWLEDGE]
    matrix = TfidfVectorizer(stop_words="english").fit_transform(docs + [" ".join(terms)])
    scores = (matrix[:-1] @ matrix[-1].T).toarray().ravel()
    return [dict(FRAUD_KNOWLEDGE[i], relevance_score=round(float(scores[i]), 4))
            for i in scores.argsort()[::-1][:4] if scores[i] > 0]


def review(tx, evidence, progress):
    import httpx
    from openai import OpenAI
    # No environment proxy, cloud credentials, redirects or remote fallback.
    with OpenAI(base_url="http://127.0.0.1:11434/v1/", api_key="ollama",
                http_client=httpx.Client(trust_env=False, follow_redirects=False),
                max_retries=0) as client:
        return run_agents(tx, evidence, progress, client)


def run_agents(tx, evidence, progress, client):
    planner, risk, fraud, insight, evaluator = (
        PlannerAgent(), RiskAgent(), FraudAgent(), InsightAgent(), EvaluatorAgent()
    )
    agents = [planner, risk, fraud, insight, evaluator]
    for agent in agents:
        agent.model = "llama3.2:3b"
        agent._client = client
        agent.determinism = replace(agent.determinism, max_retries=0, timeout_s=180)
    rules = retrieve_local(tx)
    score, anomaly = evidence["risk_score"], evidence["anomaly_score"]
    unusual, action = evidence["is_anomaly"], evidence["mcts_action"]
    progress("Planner")
    plan = planner.plan(tx)
    progress("Risk analyst")
    risk_text = risk.interpret(tx, score)
    progress("Fraud specialist")
    fraud_text = fraud.analyze(tx, anomaly, unusual, rules)
    progress("Insight analyst")
    synthesis = insight.synthesize(tx, plan, risk_text, fraud_text, score, anomaly)
    progress("Evaluator")
    decision = evaluator.decide(tx, score, anomaly, unusual, action, synthesis)
    outputs = dict(planner=plan, risk=risk_text, fraud=fraud_text,
                   insight=synthesis, evaluator=decision["reason"])
    invalid = [a.name for a in agents if a.last_trace and not a.last_trace.output_valid]
    if invalid:
        decision = dict(decision="FLAG", confidence=0.0,
                        reason="Human review required. Invalid response from " + ", ".join(invalid))
    return {**evidence, **decision, "agent_reasoning": outputs, "rag_rules_matched": rules}
