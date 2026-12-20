"""Isolated dashboard demo UI. No broker, no live history, no fabricated scores."""
from src.data.demo_cases import demo_transaction, demo_review, local_model_evidence, DEMO_SEED


def render_demo(st, analyze_live, *, local_only=False):
    st.title("AFDIS | Transaction review demo")
    st.caption("Two fixed synthetic transactions · no customer data")
    provider = "Local agents (Ollama)" if local_only else "Live AI (Together)"
    mode = st.radio("Execution", ["Deterministic offline walkthrough", provider],
                    horizontal=True, key="demo_execution")
    offline = mode == "Deterministic offline walkthrough"
    if offline:
        st.info("Offline: actual local ML and seeded simulation when artifacts are available. "
                "Illustrative rules replace vector search and LLM agents; final decision is a rule baseline.")
    elif local_only:
        st.info("Five agents share llama3.2:3b on this computer. TF-IDF retrieves rules locally. "
                "The simulation uses the number of triggered checks. Agent responses may vary.")
    else:
        st.info("Live: existing ML, vector search and five LLM agents. Fixed inputs and MCTS seed; "
                "LLM output and runtime can vary. Requires a Together API key.")
    case = st.radio("Synthetic case", ["normal", "suspicious"], horizontal=True,
                    format_func=str.title, key="demo_case")
    tx = demo_transaction(case)
    cols = st.columns(4)
    cols[0].metric("Amount", f"${tx['amount']:,.2f}")
    cols[1].metric("Usual spending", f"{tx['amount_vs_avg']:.1f}×")
    cols[2].metric("Location", tx["location"])
    cols[3].metric("Hour", f"{tx['hour']:02d}:00")
    st.caption(f"{tx['merchant_type'].title()} · "
               f"{'Known' if tx['is_known_merchant'] else 'Unfamiliar'} merchant · "
               f"{'Home' if tx['is_home_city'] else 'Away from home'} city")
    key = (mode, case)
    histories = st.session_state.setdefault("demo_results", {})
    a, b = st.columns(2)
    if b.button("Reset demo", use_container_width=True):
        histories.clear()
        st.rerun()
    if a.button("Analyze transaction", type="primary", use_container_width=True):
        histories.pop(key, None)
        if offline:
            result = demo_review(tx)
            with st.spinner("Computing local evidence…"):
                try:
                    result["model_evidence"] = local_model_evidence(tx)
                except Exception:
                    result["model_evidence"] = None
            histories[key] = result
        elif local_only:
            try:
                histories[key] = analyze_live(tx)
            except Exception as exc:
                st.error(f"Local analysis failed ({type(exc).__name__}). Check the ML setup and "
                         "open Ollama with llama3.2:3b installed, or select the offline walkthrough.")
        else:
            from config import TOGETHER_API_KEY
            if not TOGETHER_API_KEY:
                st.error("Set TOGETHER_API_KEY in .env, restart the app, or choose the offline walkthrough.")
            else:
                try:
                    histories[key] = analyze_live(tx, seed=DEMO_SEED, use_broker=False)
                except Exception:
                    st.error("Live analysis failed. Check the API key, model artifacts and embedding cache, "
                             "or use the offline walkthrough. No decision was recorded.")
    result = histories.get(key)
    if result is None:
        return
    if offline:
        st.subheader(f"Baseline decision: {result['decision']}")
        st.write(result["reason"])
        st.subheader("Local model evidence")
        evidence = result["model_evidence"]
        if evidence is None:
            st.warning("ML artifacts or dependencies unavailable. ML and simulation were not executed; "
                       "only the illustrative rule baseline is shown.")
        else:
            c1, c2, c3 = st.columns(3)
            c1.metric("XGBoost score", f"{evidence['risk_score']:.4f}")
            c2.metric("Isolation Forest score", f"{evidence['anomaly_score']:.4f}")
            c3.metric("Simulation recommendation", evidence["mcts_action"])
            st.caption(f"{evidence['mcts_simulations']} seeded simulations; rule count substitutes for RAG hits.")
            with st.expander("Simulation details"):
                st.table(evidence["mcts_summary"])
        st.subheader("Illustrative review rules")
        if result["signals"]:
            for signal in result["signals"]:
                st.write("• " + signal)
        else:
            st.write("No walkthrough rules triggered.")
    else:
        st.subheader(f"Review decision: {result['decision']}")
        st.write(result["reason"])
        st.caption("Evaluator-reported confidence is not a validated probability.")
        for name, summary in result["agent_reasoning"].items():
            with st.expander(name.title()):
                st.write(summary)
        st.write("Risk score:", result["risk_score"], "· MCTS:", result["mcts_action"])
        st.write("Retrieved rules:", result["rag_rules_matched"])
    comparison = [
        {"Case": c.title(), "Decision": histories[(mode, c)]["decision"]}
        for c in ("normal", "suspicious") if (mode, c) in histories
    ]
    st.subheader("Demo comparison")
    st.table(comparison)
