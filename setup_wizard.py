import importlib.util
import os
import subprocess
from pathlib import Path

import requests
import streamlit as st


ENV_PATH = Path(".env")
REQUIRED_PACKAGES = [
    "streamlit",
    "pandas",
    "numpy",
    "requests",
    "chromadb",
    "sentence_transformers",
    "pypdf",
    "torch",
    "transformers",
    "dotenv",
    "github",
]
RECOMMENDED_OLLAMA_MODELS = [
    "mistral",
    "llama3",
    "deepseek-coder:6.7b",
    "qwen3:14b",
]


def _load_env_file():
    values = {}
    if not ENV_PATH.exists():
        return values

    for line in ENV_PATH.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def _save_env_values(new_values):
    values = _load_env_file()
    values.update({key: value for key, value in new_values.items() if value is not None})

    lines = [
        "# Chandu AI Lab local configuration",
        "# This file stays on this machine. Do not commit real tokens.",
    ]
    for key in sorted(values):
        lines.append(f"{key}={values[key]}")

    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    for key, value in values.items():
        os.environ[key] = value


def _mask(value):
    if not value:
        return "not set"
    if len(value) <= 8:
        return "***"
    return f"{value[:4]}...{value[-4:]}"


def _package_installed(import_name):
    return importlib.util.find_spec(import_name) is not None


def _ollama_status():
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        response.raise_for_status()
        data = response.json()
        models = [item.get("name", "") for item in data.get("models", [])]
        return True, models, ""
    except Exception as e:
        return False, [], str(e)


def _git_status():
    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return result.returncode == 0, result.stdout.strip() or result.stderr.strip()
    except Exception as e:
        return False, str(e)


def _python_status():
    return ".".join(map(str, os.sys.version_info[:3]))


def _status_badge(ok, label, detail=""):
    if ok:
        st.success(f"{label}: ready" + (f" - {detail}" if detail else ""))
    else:
        st.warning(f"{label}: needs setup" + (f" - {detail}" if detail else ""))


def show_setup_wizard_page(page_header):
    page_header("SET", "System Setup", "Configure this machine before using the full AI Lab")

    env_values = _load_env_file()
    github_token = os.getenv("GITHUB_TOKEN") or env_values.get("GITHUB_TOKEN", "")
    github_username = os.getenv("GITHUB_USERNAME") or env_values.get("GITHUB_USERNAME", "")

    st.subheader("Machine Readiness")
    col1, col2, col3 = st.columns(3)

    with col1:
        _status_badge(True, "Python", _python_status())

    with col2:
        git_ok, git_detail = _git_status()
        _status_badge(git_ok, "Git", git_detail)

    with col3:
        ollama_ok, ollama_models, ollama_error = _ollama_status()
        _status_badge(ollama_ok, "Ollama", f"{len(ollama_models)} model(s)" if ollama_ok else "not running")

    st.divider()

    st.subheader("Local Credentials")
    st.caption("These values are written to `.env` on this machine only.")

    with st.form("local_setup_env"):
        token_input = st.text_input(
            "GitHub token",
            value=github_token,
            type="password",
            placeholder="ghp_... or github_pat_...",
        )
        username_input = st.text_input(
            "GitHub username",
            value=github_username,
            placeholder="your GitHub username",
        )
        ollama_url_input = st.text_input(
            "Ollama URL",
            value=os.getenv("OLLAMA_URL") or env_values.get("OLLAMA_URL", "http://localhost:11434"),
        )
        save_clicked = st.form_submit_button("Save Local Setup")

    if save_clicked:
        _save_env_values({
            "GITHUB_TOKEN": token_input.strip(),
            "GITHUB_USERNAME": username_input.strip(),
            "OLLAMA_URL": ollama_url_input.strip() or "http://localhost:11434",
            "CHANDU_SETUP_COMPLETE": "1",
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
        })
        st.success("Saved local setup to `.env`. Restart Streamlit if a page already loaded old values.")

    st.markdown(f"GitHub token: `{_mask(github_token)}`")
    st.markdown(f"GitHub username: `{github_username or 'not set'}`")

    st.divider()

    st.subheader("Python Packages")
    missing = []
    for package in REQUIRED_PACKAGES:
        ok = _package_installed(package)
        if not ok:
            missing.append(package)
        st.write(("OK" if ok else "MISSING") + f" `{package}`")

    if missing:
        st.code("pip install -r requirements.txt", language="powershell")
    else:
        st.success("All checked Python packages are importable.")

    st.divider()

    st.subheader("Ollama Models")
    if ollama_ok:
        installed = set(ollama_models)
        for model in RECOMMENDED_OLLAMA_MODELS:
            base_match = any(item == model or item.startswith(model + ":") for item in installed)
            st.write(("OK" if base_match else "PULL") + f" `{model}`")

        missing_models = [
            model for model in RECOMMENDED_OLLAMA_MODELS
            if not any(item == model or item.startswith(model + ":") for item in installed)
        ]
        if missing_models:
            st.code("\n".join(f"ollama pull {model}" for model in missing_models), language="powershell")
    else:
        st.warning("Start Ollama first, then refresh this page.")
        st.code("ollama serve", language="powershell")

    st.divider()

    st.subheader("Knowledge Base")
    try:
        from core.rag_engine import get_collection
        collection = get_collection()
        st.success(f"Chroma collection `{collection.name}` is ready with {collection.count()} chunk(s).")
    except Exception as e:
        st.warning(f"Vector store is not ready yet: {e}")

    st.caption("Upload PDFs in the Knowledge page to populate the local vector database.")
