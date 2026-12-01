import streamlit as st
from langchain_ollama import OllamaLLM

from config.models import CODE_KEYWORDS, CODE_MODEL
from core.escalation import escalate_response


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

    creator_mode = st.checkbox("Creator Mode - full technical detail")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask your AI Lab...")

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
