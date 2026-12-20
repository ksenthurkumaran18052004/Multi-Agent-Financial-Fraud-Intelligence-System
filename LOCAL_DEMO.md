# Local interview demo

On Windows with Python 3.11–3.13, extract the branch ZIP into a short folder such as C:\AFDIS. Double-click start_local.cmd. The first run installs the demo dependencies in .venv-local. Subsequent runs reuse them. Open http://127.0.0.1:8501 if a tab does not open. Leave the terminal open and press Ctrl+C to stop. If the launcher reports that Python is missing, check python --version in PowerShell.

On other systems create a Python virtual environment, install requirements-local.txt, then run python -m streamlit run local_demo.py --server.address=127.0.0.1.

## Recording

1. Select Deterministic offline walkthrough. Click Normal and Analyze transaction. The rule baseline and the seeded simulation should both show APPROVE.
2. Click Suspicious and Analyze transaction. Look for the rule baseline FLAG and the separate simulation recommendation BLOCK. The baseline flags any triggered rule. This is a synthetic example, not evidence of accuracy. If ML is unavailable, skip the model and simulation claims.
3. Optional. Start Ollama with llama3.2:3b installed and choose Local agents (Ollama). Analyze before recording and keep the tab open. Return to the same mode and case to see that session's previous result. Reset demo clears all results. A format failure leads to human review. Do not present a format failure as a judgment about a payment.
4. This entry point sends no transactions to Together AI or Redis. Local agents use TF-IDF search over the project rules. The simulation uses the count of triggered checks. The original dashboard, full FAISS pipeline and API remain separate via requirements.txt and run_dashboard.py.

## Timing

Open with the question on slide 1. Explain the five roles on slide 2. At 0:35 switch to the dashboard. At 0:55 switch cases. At 1:20 explain the difference between the simulation and rule decision. At 1:45 close with the human review safeguard.
