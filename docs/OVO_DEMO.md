# OVO Talent — two-minute project recording

## Run and preflight

From the repository root, on the demo branch:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p test_demo_mode.py -v
python -m pytest -q
python run_dashboard.py
```

Open the Streamlit URL printed in the terminal (normally http://localhost:8501).
In the sidebar choose **OVO project demo**. Select **Deterministic offline
walkthrough**, then **Reset demo**. Run Normal and Suspicious before recording
to check the installed model artifacts: the XGBoost and Isolation Forest scores
and the seeded simulation must appear if the local artifact stack works.
If not, the UI shows the rule-only baseline and explicitly says that models
were not executed. Do not describe model scores in that case.

For an actual agent execution, configure your own Together key in the existing
local `.env` file, restart the app, select **Live AI (Together)**, and pre-run
both cases (also warms the vector embedding model/cache). Check evaluator output
and rule results; do not promise a particular live output or duration. This mode
uses the existing five agents, ML models, FAISS retrieval and MCTS. Capture
a short genuine live-result clip in advance if possible; avoid waiting on
API calls in the two-minute recording. Do not show credentials or customer data.

The offline walkthrough is deliberately separate from the live stream and
does not use Redis, the LLM provider, or embedding downloads. It uses fixed
synthetic transactions, a rule-only review decision and (when available)
real local ML scores plus seeded MCTS with rule count in place of RAG hits.
The baseline is illustrative, not a validated fraud detector.

## Recording plan — 120 seconds

| Time | Screen action | Speak |
| --- | --- | --- |
| 0:00–0:15 | Face camera briefly, then show dashboard | “Hi, I'm Senthur Kumaran, a master's student in computer science at Northwestern. I built a multi-agent financial fraud intelligence system to turn suspicious transaction signals into an explainable review recommendation.” |
| 0:15–0:35 | Point at the execution selector; optionally show a genuine precomputed live result | “The live pipeline combines XGBoost risk scoring, Isolation Forest anomaly detection, knowledge retrieval using FAISS, and a Monte Carlo decision simulation. Five specialized language-model agents plan the investigation, interpret risk, analyze fraud patterns, synthesize evidence, and make a final recommendation.” |
| 0:35–0:55 | Select offline mode, Normal, Analyze transaction | “For this reproducible demonstration, I'm using fixed synthetic inputs. This first transaction is a forty-two-dollar grocery purchase at a familiar merchant in the customer's home city, close to their normal spending. The illustrative review baseline approves it.” |
| 0:55–1:20 | Select Suspicious, Analyze transaction; show review rules | “Now compare a nine-hundred-and-fifty-dollar electronics purchase at three in the morning, over nine times typical spending, outside the customer's home city, at an unfamiliar merchant. The baseline flags it for human review and shows the four signals that triggered that recommendation.” |
| 1:20–1:40 | Show local model evidence if available; otherwise show the baseline comparison. | “In offline mode, the trained local models and seeded simulation provide evidence when installed; the final decision here is rule-based, not an LLM response. In live mode, the agents instead use retrieved fraud knowledge and their individual analyses.” |
| 1:40–2:00 | Show both decisions in Demo comparison; finish on camera | “The key design choice is to separate numerical evidence, specialist analysis, and decision-making, so reviewers have more than a black-box score. Malformed evaluator output routes to human review. This project demonstrates how I approach building AI systems that are explainable, testable, and practical. Thank you.” |

If local ML evidence is unavailable, replace the 1:20 line with: “This run
shows only the offline rules; the model artifacts are unavailable on this
machine. The full live pipeline adds ML scores, vector retrieval, simulation,
and language-model agents.” Never present the offline results as live agent
outputs. Consider using a genuine precomputed live result to highlight the
AI component, especially for an AI internship.

Do not cite accuracy, F1, AUC, latency, calibrated confidence, or production
readiness from the walkthrough. The two cases illustrate behavior; they are
not an evaluation dataset. City names are illustrative, and the rule matches
a location mismatch, not any inherent risk of a particular city.

## Audit and verification notes

- Preserved existing live dashboard and API entry points.
- Added isolated case selection and history, deterministic rules and optional
  real local evidence, and fixed inputs with seed for live AI comparison.
- Corrected the dashboard's flag/block rate label and broker memory source,
  bounded Redis read waits, skipped Redis acknowledgments for memory records,
  and stopped streaming after failed analysis without acknowledging the failure.
- Aligned 0/1 agent contract validation with the synthetic transaction flags,
  cast model anomaly flags to native booleans, and routed malformed evaluator
  results to human review.
- Seven dependency-light regression tests passed during preparation; mocked
  model calls test the wiring, not quality. Full pytest, actual model inference,
  Redis integration, live Together calls and visual dashboard testing were
  not verified in the preparation environment (missing dependencies and
  unavailable package installation). Run the preflight locally before filming.
