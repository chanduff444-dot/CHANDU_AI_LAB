import getpass
import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / ".env"

REQUIRED_DIRS = [
    "data",
    "data/logs",
    "data/warehouse",
    "data/vector_store",
    "data/memory_store",
    "data/models",
    "tool_outputs/videos",
    "tool_outputs/video_projects",
    "datasets",
]

OLLAMA_MODELS = [
    "mistral",
    "llama3",
    "deepseek-coder:6.7b",
    "qwen3:14b",
]


def run(args, timeout=None):
    try:
        return subprocess.run(
            args,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError as exc:
        return subprocess.CompletedProcess(args=args, returncode=127, stdout="", stderr=str(exc))


def ask(prompt, default="", secret=False):
    label = f"{prompt}"
    if default:
        label += f" [{default}]"
    label += ": "

    value = getpass.getpass(label) if secret else input(label)
    return value.strip() or default


def ask_yes_no(prompt, default=True):
    suffix = "Y/n" if default else "y/N"
    answer = input(f"{prompt} [{suffix}]: ").strip().lower()
    if not answer:
        return default
    return answer in {"y", "yes"}


def load_env():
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


def save_env(values):
    existing = load_env()
    existing.update({key: value for key, value in values.items() if value is not None})

    lines = [
        "# Chandu AI Lab local configuration",
        "# Keep this file private. Do not commit real tokens.",
    ]
    for key in sorted(existing):
        lines.append(f"{key}={existing[key]}")

    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def ensure_dirs():
    print("\n[1/7] Creating local runtime folders...")
    for path in REQUIRED_DIRS:
        (ROOT / path).mkdir(parents=True, exist_ok=True)

    log_file = ROOT / "data" / "logs" / "interactions.json"
    if not log_file.exists():
        log_file.write_text("[]\n", encoding="utf-8")

    projects_file = ROOT / "chandu_lab" / "projects.json"
    projects_file.parent.mkdir(parents=True, exist_ok=True)
    if not projects_file.exists():
        projects_file.write_text(json.dumps({"projects": []}, indent=4), encoding="utf-8")

    print("Runtime folders ready.")


def install_python_requirements():
    print("\n[2/7] Python dependencies...")
    if not ask_yes_no("Install/update Python packages from requirements.txt?", True):
        print("Skipped package install.")
        return

    result = run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"], timeout=1800)
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        raise RuntimeError("pip install failed")


def configure_env():
    print("\n[3/7] Local keys and paths...")
    current = load_env()

    github_username = ask("GitHub username", current.get("GITHUB_USERNAME", ""))
    github_token = ask("GitHub token (hidden, leave blank to skip)", current.get("GITHUB_TOKEN", ""), secret=True)
    ollama_url = ask("Ollama URL", current.get("OLLAMA_URL", "http://localhost:11434"))

    save_env({
        "GITHUB_USERNAME": github_username,
        "GITHUB_TOKEN": github_token,
        "OLLAMA_URL": ollama_url,
        "CHANDU_SETUP_COMPLETE": "1",
    })
    print(".env saved for this machine.")


def check_git():
    print("\n[4/7] Git...")
    result = run(["git", "--version"], timeout=10)
    if result.returncode == 0:
        print(result.stdout.strip())
    else:
        print("Git was not found in PATH. Install Git if you want GitHub tools and push/pull commands.")


def setup_ollama():
    print("\n[5/7] Ollama models...")
    result = run(["ollama", "list"], timeout=20)
    if result.returncode != 0:
        print("Ollama is not running or not installed.")
        print("Install Ollama, run `ollama serve`, then run this installer again.")
        return

    installed = result.stdout
    print(installed)

    if not ask_yes_no("Pull recommended Ollama models now?", True):
        print("Skipped Ollama model pulls.")
        return

    for model in OLLAMA_MODELS:
        if model in installed:
            print(f"{model} already present.")
            continue
        print(f"Pulling {model}...")
        pull = subprocess.Popen(["ollama", "pull", model], cwd=ROOT)
        code = pull.wait()
        if code != 0:
            print(f"Could not pull {model}. You can run manually: ollama pull {model}")


def warm_python_models():
    print("\n[6/7] Warming local AI caches...")
    if not ask_yes_no("Download/warm embedding and emotion models now?", True):
        print("Skipped local model warmup.")
        return

    code = """
from core.rag_engine import get_collection, get_embedding_model
from core.memory_engine import get_collection as get_memory_collection, get_embedding_model as get_memory_model
from core.models.emotion_model import predict_emotion_raw

docs = get_collection()
memory = get_memory_collection()
get_embedding_model()
get_memory_model()
predict_emotion_raw("hello")
print("Chroma and local ML caches are ready.")
print("Docs collection:", docs.name, docs.count())
print("Memory collection:", memory.name, memory.count())
"""
    result = run([sys.executable, "-c", code], timeout=1800)
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        print("Warmup did not fully complete. The app can still run, but first use may download/cache models.")


def ingest_existing_pdfs():
    print("\n[7/7] Knowledge PDFs...")
    pdfs = list((ROOT / "datasets").rglob("*.pdf"))
    if not pdfs:
        print("No PDFs found in datasets/. Upload PDFs later from the Knowledge page.")
        return

    print(f"Found {len(pdfs)} PDF(s) in datasets/.")
    if not ask_yes_no("Ingest these PDFs into Chroma now?", True):
        print("Skipped PDF ingestion.")
        return

    result = run([sys.executable, "-m", "ingestion.pdf_ingest"], timeout=3600)
    print(result.stdout)
    if result.returncode != 0:
        print(result.stderr)
        print("PDF ingestion had errors. You can retry from the Knowledge page.")


def main():
    if any(arg in {"-h", "--help", "help"} for arg in sys.argv[1:]):
        print("CHANDU AI LAB - First System Setup")
        print()
        print("Usage:")
        print("  python install_chandu.py")
        print("  install_chandu.bat")
        print()
        print("This interactive installer prepares a new PC by:")
        print("  - installing requirements.txt packages")
        print("  - asking for GitHub username/token and Ollama URL")
        print("  - creating local data folders")
        print("  - pulling recommended Ollama models")
        print("  - warming embedding/emotion model caches")
        print("  - optionally ingesting PDFs from datasets/")
        return

    print("=" * 64)
    print("CHANDU AI LAB - First System Setup")
    print("=" * 64)
    print("This prepares a new PC so Chandu runs smoothly during normal use.")

    ensure_dirs()
    install_python_requirements()
    configure_env()
    check_git()
    setup_ollama()
    warm_python_models()
    save_env({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"})
    ingest_existing_pdfs()

    print("\nSetup complete.")
    print("Start the lab with:")
    print("  streamlit run lab_app.py")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSetup cancelled.")
    except Exception as e:
        print(f"\nSetup failed: {e}")
        raise
