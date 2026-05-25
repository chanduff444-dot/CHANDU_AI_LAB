import os
from pathlib import Path


def _load_dotenv_light():
    env_path = Path(".env")
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def setup_complete():
    _load_dotenv_light()
    return os.getenv("CHANDU_SETUP_COMPLETE", "").strip() == "1"


def warm_runtime_caches():
    _load_dotenv_light()

    status = {
        "rag": False,
        "memory": False,
        "emotion": False,
        "errors": [],
    }

    try:
        from core.rag_engine import get_collection, get_embedding_model
        get_collection()
        get_embedding_model()
        status["rag"] = True
    except Exception as e:
        status["errors"].append(f"rag: {e}")

    try:
        from core.memory_engine import get_collection, get_embedding_model
        get_collection()
        get_embedding_model()
        status["memory"] = True
    except Exception as e:
        status["errors"].append(f"memory: {e}")

    try:
        from core.models.emotion_model import predict_emotion_raw
        predict_emotion_raw("hello")
        status["emotion"] = True
    except Exception as e:
        status["errors"].append(f"emotion: {e}")

    return status
