import streamlit as st
from langchain_ollama import OllamaLLM

from config.models import MODEL_MAP
from core.agent_engine import AgentEngine


def call_llm(model: str, prompt: str) -> str:
    try:
        llm = OllamaLLM(model=model)
        return llm.invoke(prompt)
    except Exception as e:
        return f"LLM Error ({model}): {e}"


def evaluate_code(code: str, model: str) -> str:
    prompt = f"""Analyze this web app.

Return SHORT bullet points:
- UI issues
- Bugs
- Missing features

Code:
{code[:3000]}
"""
    return call_llm(model, prompt)


def improve_code(code: str, issues: str, model: str) -> str:
    prompt = f"""You are a frontend developer.

STRICT RULE:
- Return ONLY full HTML code
- NO explanation, NO text, NO comments outside code

Fix and improve this app based on these issues:
{issues}

Code:
{code[:4000]}
"""
    return call_llm(model, prompt)


def extract_html(code: str) -> str:
    lower = code.lower()
    start = lower.find("<!doctype html")
    if start == -1:
        start = lower.find("<html")
    return code[start:] if start != -1 else code


def agent_improve_loop(code: str, model: str, steps: int = 2) -> str:
    for i in range(steps):
        st.markdown(f"#### Improvement Step {i + 1}")
        with st.spinner("Evaluating..."):
            issues = evaluate_code(code, model)
        st.code(issues)
        if "no issues" in issues.lower():
            st.success("No issues found - stopping early.")
            break
        with st.spinner(f"Improving (step {i + 1})..."):
            code = improve_code(code, issues, model)
    return code


def run_multi_agent_debate(task: str, model: str, rounds: int = 1) -> dict:
    """3-Agent Debate (Architect vs Critic -> Judge Synthesizer) to produce a stronger spec."""
    architect_prompt = (
        "You are the Architect Agent. Propose a crisp, modern implementation plan "
        "(layout, state, key features, edge cases) in concise bullet points for:\n"
        f"{task}"
    )
    architect_plan = call_llm(model, architect_prompt)

    critic_notes = ""
    for r in range(rounds):
        critic_prompt = (
            f"You are the Critic Agent (Round {r + 1}). Challenge this architecture plan. "
            "Find UX flaws, missing edge cases, responsiveness issues, or bugs in short bullets:\n"
            f"Task: {task}\n\nPlan:\n{architect_plan[:2500]}"
        )
        critic_notes = call_llm(model, critic_prompt)

    judge_prompt = (
        "You are the Lead Synthesizer / Judge Agent. Combine the Architect's plan and the "
        "Critic's feedback into ONE concise, actionable final build specification:\n"
        f"Task: {task}\n\nArchitect:\n{architect_plan[:2000]}\n\nCritic:\n{critic_notes[:2000]}"
    )
    final_spec = call_llm(model, judge_prompt)
    return {
        "architect": architect_plan,
        "critic": critic_notes,
        "judge": final_spec,
    }


def show_builder_page(page_header, orchestrator):
    page_header("Builder", "Builder Mode", "Generate, preview, and download real applications")

    model_choice = st.selectbox("Model", list(MODEL_MAP.keys()))
    selected_model = MODEL_MAP[model_choice]

    col1, col2, col3, col4 = st.columns([1.4, 1.4, 1, 1])
    with col1:
        debate_mode = st.checkbox("Multi-Agent Debate Mode", value=False)
    with col2:
        auto_improve = st.checkbox("Auto-Improve (agent loop)")
    with col3:
        steps = st.slider("Max Steps", 1, 10, 3)
    with col4:
        retries = st.slider("Retries", 0, 3, 1)

    user_input = st.text_input(
        "Describe the app you want to build",
        placeholder="e.g. A todo list with dark mode and local storage",
    )

    if "agent_logs" not in st.session_state:
        st.session_state.agent_logs = []

    if st.button("Run Agent") and user_input.strip():
        build_prompt = user_input.strip()

        if debate_mode:
            st.markdown("### Multi-Agent Debate (Architect vs Critic → Judge)")
            with st.spinner("Agents debating architecture and edge cases..."):
                debate = run_multi_agent_debate(build_prompt, selected_model, rounds=1)
            d1, d2, d3 = st.tabs(["Architect Proposal", "Critic Review", "Judge Final Spec"])
            with d1:
                st.markdown(debate["architect"])
            with d2:
                st.markdown(debate["critic"])
            with d3:
                st.markdown(debate["judge"])
            build_prompt = (
                f"{build_prompt}\n\nFollow this synthesized engineering specification:\n"
                f"{debate['judge'][:2500]}"
            )

        agent = AgentEngine(orchestrator, model=selected_model)

        with st.spinner("Agent working..."):
            try:
                result = agent.run(build_prompt, max_steps=steps, retries=retries)
                final_output = result["final"]
                logs = result["steps"]
            except Exception as e:
                st.error(f"Agent error: {e}")
                st.stop()

        st.session_state.agent_logs = logs

        if auto_improve:
            st.markdown("### Auto-Improvement Loop")
            final_output = agent_improve_loop(final_output, selected_model, steps=steps)

        final_output = extract_html(final_output)
        is_html = "<html" in final_output.lower() or "<!doctype html" in final_output.lower()

        st.markdown("---")
        st.subheader("Live Preview")

        if is_html:
            st.components.v1.html(final_output, height=520, scrolling=True)
            st.divider()
            with st.expander("View Source Code"):
                st.code(final_output, language="html")
            st.download_button(
                "Download HTML",
                data=final_output,
                file_name="app.html",
                mime="text/html",
            )
        else:
            st.code(final_output, language="python")

    if st.session_state.agent_logs:
        with st.sidebar:
            st.markdown("---")
            st.markdown("**Agent Steps**")
            for step in st.session_state.agent_logs:
                with st.expander(f"Step {step['step']} - {step['type']}"):
                    st.code(step["output"])
