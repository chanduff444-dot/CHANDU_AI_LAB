import streamlit as st
from langchain_ollama import OllamaLLM

from config.models import CODE_KEYWORDS, CODE_MODEL
from core.escalation import escalate_response
from core.voice_engine import transcribe_audio_bytes


def is_code_request(text: str) -> bool:
    action_words = {"write", "build", "create", "implement", "generate", "make"}
    words = set(text.lower().split())
    return bool(words & action_words) and bool(words & CODE_KEYWORDS)


def call_llm(model: str, prompt: str) -> str:
    try:
        llm = OllamaLLM(model=model)
        return llm.invoke(prompt)
    except Exception as e:
        return f"LLM Error ({model}): {e}"


def code_mode_llm(user_input: str, model: str = CODE_MODEL) -> str:
    prompt = f"""You are an expert programmer.

Rules:
- Only return code
- No explanation
- Proper indentation
- Complete working code

Task:
{user_input}
"""
    return call_llm(model, prompt)


def show_brain_page(page_header, orchestrator):
    page_header("Brain", "Hybrid Brain", "Auto-routing between code, chat, and retrieval")

    top_c1, top_c2 = st.columns([1.4, 1.6])
    with top_c1:
        creator_mode = st.checkbox("Creator Mode - full technical detail")
    with top_c2:
        voice_audio = st.audio_input("Voice Input (Local Whisper)")

    voice_prompt = None
    if voice_audio is not None:
        raw_bytes = voice_audio.getvalue()
        audio_sig = hash(raw_bytes)
        if st.session_state.get("last_brain_voice_sig") != audio_sig:
            st.session_state.last_brain_voice_sig = audio_sig
            with st.spinner("Transcribing voice locally with Whisper..."):
                try:
                    transcript, backend = transcribe_audio_bytes(raw_bytes)
                    if transcript:
                        st.toast(f"Transcribed via {backend}")
                        voice_prompt = transcript
                    else:
                        st.warning("Could not detect speech in audio.")
                except Exception as exc:
                    st.warning(str(exc))

    if "messages" not in st.session_state:
        st.session_state.messages = []

    quick_prompt = None
    if not st.session_state.messages:
        st.markdown(
            """
            <div style="
                background: linear-gradient(135deg, #131926 0%, #1c1a12 65%, #241e0d 100%);
                border: 1px solid rgba(243, 198, 63, 0.35);
                border-radius: 18px;
                padding: 2rem 2.2rem;
                margin: 0.75rem 0 1.25rem 0;
                box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
            ">
                <div style="
                    display:inline-block; font-size:0.7rem; font-weight:700;
                    letter-spacing:1.2px; text-transform:uppercase;
                    color:#f3c63f; background:rgba(243,198,63,0.12);
                    border:1px solid rgba(243,198,63,0.3);
                    padding:4px 10px; border-radius:99px; margin-bottom:0.8rem;
                ">CHANDU AI LAB • HYBRID BRAIN</div>
                <div style="font-size:1.65rem; font-weight:700; color:#f8fafc; line-height:1.25;">
                    Personal AI Operating System — Ready for Deep Work
                </div>
                <div style="font-size:0.9rem; color:#9aa0a6; margin-top:0.5rem; max-width:680px; line-height:1.55;">
                    Auto-routes your questions across local Ollama models, code generation, and your Chroma
                    knowledge base while tracking your Cognitive Skill Index in real time.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        starters = [
            "Explain OLAP Roll-up vs Drill-down with a real example",
            "Write a Python binary search function with complexity analysis",
            "Derive the gradient descent update rule step by step",
            "Summarize key concepts from my uploaded PDF notes",
        ]
        cols = st.columns(2)
        for idx, starter in enumerate(starters):
            if cols[idx % 2].button(starter, key=f"brain_starter_{idx}", use_container_width=True):
                quick_prompt = starter

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    typed_input = st.chat_input("Ask your AI Lab...")
    user_input = voice_prompt or quick_prompt or typed_input

    if not user_input:
        return

    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            if is_code_request(user_input):
                response = code_mode_llm(user_input)
                response_type = "code"
            else:
                try:
                    result = orchestrator.process(user_input, creator_mode=creator_mode)
                    response = result["response"]
                    response_type = result.get("type", "chat")
                except Exception as e:
                    response = f"Orchestrator error: {e}"
                    response_type = "error"

        if response_type == "code":
            st.code(response, language="python")
        elif response_type == "error":
            st.error(response)
        else:
            response = escalate_response(response, user_input, mode="Chat")
            st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
