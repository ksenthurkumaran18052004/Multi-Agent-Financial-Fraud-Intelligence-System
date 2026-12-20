"""Run the existing five agent roles with one local Ollama model."""
import json
import math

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
    rules = retrieve_local(tx)
    score, anomaly = evidence["risk_score"], evidence["anomaly_score"]
    unusual, action = evidence["is_anomaly"], evidence["mcts_action"]
    outputs, errors = {}, {}
    result = {**evidence, "agent_reasoning": outputs, "validation_errors": errors,
              "rag_rules_matched": rules}

    def ask(agent, label, prompt, count):
        progress(label)
        name = agent.contract.agent_name
        fields = ({f"point_{i+1}": {"type": "string"} for i in range(count)} if count else {
            "decision": {"type": "string", "enum": ["APPROVE", "FLAG", "BLOCK"]},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "reason": {"type": "string"},
        })
        schema = {"type": "object", "properties": fields, "required": list(fields),
                  "additionalProperties": False}
        instruction = (f"Write {count} distinct concise observations, one per point."
                       if count else "Choose APPROVE, FLAG for human review, or BLOCK. Explain why.")
        response = client.chat.completions.create(
            model="llama3.2:3b", temperature=0, timeout=180, max_tokens=320,
            messages=[{"role": "system", "content": (
                f"You are the {label}. {agent.contract.objective} {instruction} "
                "Use only the supplied evidence. Risk scores are not proof of fraud. "
                "Retrieved examples are references, not verified events. Return only JSON "
                "with these fields: " + ", ".join(fields))},
                {"role": "user", "content": prompt}],
            response_format={"type": "json_schema", "json_schema": {
                "name": name, "strict": True, "schema": schema}},
        )
        try:
            choice = response.choices[0]
            if choice.finish_reason == "length":
                raise ValueError
            obj = json.loads(choice.message.content)
            if not isinstance(obj, dict) or set(obj) != set(fields):
                raise ValueError
            for key, spec in fields.items():
                if spec["type"] == "string" and (not isinstance(obj[key], str) or not obj[key].strip()):
                    raise ValueError
            if count:
                # Explicit fields preserve decimals, times and bullet formatting.
                points = [obj[k].strip() for k in fields]
                if len(set(points)) != count:
                    raise ValueError
                outputs[name] = "\n".join(points)
                return outputs[name]
            c = obj["confidence"]
            if (obj["decision"] not in fields["decision"]["enum"] or
                    type(c) not in (int, float) or not math.isfinite(c) or not 0 <= c <= 1):
                raise ValueError
            outputs[name] = obj["reason"]
            return obj
        except (ValueError, TypeError, IndexError, OverflowError):
            errors[name] = f"{label} returned an incomplete or invalid response."
            return None

    plan = ask(planner, "Planner", planner._prompt(tx), 3)
    risk_text = ask(risk, "Risk analyst", risk._prompt(tx, score), 2)
    fraud_text = ask(fraud, "Fraud specialist", fraud._prompt(tx, anomaly, unusual, rules), 3)
    if not errors:
        synthesis = ask(insight, "Insight analyst", insight._prompt(
            tx, plan, risk_text, fraud_text, score, anomaly), 4)
    if not errors:
        decision = ask(evaluator, "Evaluator", evaluator._prompt(
            tx, score, anomaly, unusual, action, synthesis), 0)
    if errors:
        decision = dict(decision="FLAG", confidence=0.0,
                        reason="Human review required because agent validation failed.")
    return {**result, **decision}
