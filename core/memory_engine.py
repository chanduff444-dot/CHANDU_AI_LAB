import time
import uuid

try:
    import chromadb
except ImportError:
    chromadb = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None


MEMORY_PATH = "data/memory_store"
MEMORY_COLLECTION = "chandu_memory"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

embedding_model = None
client = None
collection = None


def get_embedding_model():
    global embedding_model
    if SentenceTransformer is None:
        raise RuntimeError("sentence-transformers is not installed")
    if embedding_model is None:
        print("Initializing memory embedding model...")
        embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return embedding_model


def get_collection():
    global client, collection
    if chromadb is None:
        raise RuntimeError("chromadb is not installed")
    if client is None:
        print("Connecting to memory store...")
        client = chromadb.PersistentClient(path=MEMORY_PATH)
    if collection is None:
        collection = client.get_or_create_collection(name=MEMORY_COLLECTION)
    return collection


def compute_importance(user_input: str) -> float:
    lower = user_input.lower()

    emotional_keywords = [
        "struggle",
        "confused",
        "difficult",
        "important",
        "goal",
        "plan",
        "decision",
        "problem",
    ]

    if any(word in lower for word in emotional_keywords):
        return 0.8

    if any(word in lower for word in [
        "derive",
        "proof",
        "architecture",
        "optimization",
        "complexity",
    ]):
        return 0.9

    return 0.5


def store_memory(user_input: str, response: str):
    memory_text = f"""
User: {user_input}
Assistant: {response}
"""

    try:
        model = get_embedding_model()
        memory_collection = get_collection()
        embedding = model.encode(memory_text).tolist()

        memory_collection.add(
            documents=[memory_text],
            embeddings=[embedding],
            metadatas=[{
                "importance": compute_importance(user_input),
                "timestamp": time.time(),
            }],
            ids=[str(uuid.uuid4())],
        )
    except Exception as e:
        print(f"Memory store skipped: {e}")


def retrieve_memory(query: str, top_k=5):
    try:
        memory_collection = get_collection()

        if memory_collection.count() == 0:
            return ""

        model = get_embedding_model()
        query_embedding = model.encode(query).tolist()

        results = memory_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas"],
        )
    except Exception as e:
        print(f"Memory retrieval skipped: {e}")
        return ""

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    if not documents:
        return ""

    scored_memories = []

    for doc, meta in zip(documents, metadatas):
        importance = 0.5 if meta is None else meta.get("importance", 0.5)
        scored_memories.append((doc, importance))

    scored_memories.sort(key=lambda x: x[1], reverse=True)
    top_memories = [doc for doc, _ in scored_memories[:3]]

    return "\n\n".join(top_memories)
