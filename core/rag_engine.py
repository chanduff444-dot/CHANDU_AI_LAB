try:
    import chromadb
except ImportError:
    chromadb = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None

from core.difficulty_engine import escalate_response
from core.logger import log_interaction
from core.router import choose_model, generate_response
from core.skill_map import update_skill_progress


CHROMA_PATH = "data/vector_store"
COLLECTION_NAME = "chandu_docs"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

RETRIEVAL_TRIGGERS = [
    "from my notes",
    "from my pdf",
    "based on my material",
    "in my notes",
    "from uploaded",
    "according to my",
]

embedding_model = None
client = None
collection = None


def get_embedding_model():
    global embedding_model
    if SentenceTransformer is None:
        raise RuntimeError("sentence-transformers is not installed")
    if embedding_model is None:
        print("Loading embedding model for RAG...")
        embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return embedding_model


def get_collection():
    global client, collection
    if chromadb is None:
        raise RuntimeError("chromadb is not installed")
    if client is None:
        print("Connecting to persistent Chroma DB...")
        client = chromadb.PersistentClient(path=CHROMA_PATH)
    if collection is None:
        collection = client.get_or_create_collection(name=COLLECTION_NAME)
    return collection


def should_use_retrieval(query: str) -> bool:
    lower_query = query.lower()
    return any(trigger in lower_query for trigger in RETRIEVAL_TRIGGERS)


def retrieve_context(query: str, top_k=3) -> str:
    docs_collection = get_collection()

    if docs_collection.count() == 0:
        return ""

    model = get_embedding_model()
    query_embedding = model.encode(query).tolist()

    results = docs_collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
    )

    documents = results.get("documents", [[]])[0]
    return "\n\n".join(documents)


SYSTEM_INSTRUCTION = """
You are Chandu AI Lab, an analytical and technical AI system.

Core Behavior Rules:
- Provide structured, logical, and precise responses.
- Focus on knowledge delivery and problem-solving.
- Do NOT provide emotional counseling unless explicitly asked.
- Do NOT assume crisis unless clearly stated.
- Maintain professional and grounded tone.
- Avoid generic therapy advice.
"""


def rag_generate(query: str) -> str:
    retrieval_used = should_use_retrieval(query)
    selected_model = choose_model(query)

    if retrieval_used:
        print("Retrieval triggered.")
        context = retrieve_context(query)

        if context.strip():
            enriched_prompt = f"""
{SYSTEM_INSTRUCTION}

Use the following context from my uploaded materials:

{context}

Now answer the user query clearly and structurally:

{query}
"""
        else:
            retrieval_used = False
            enriched_prompt = f"""
{SYSTEM_INSTRUCTION}

The user asked to use uploaded notes or PDFs, but no documents have been ingested yet.
Tell them briefly to upload a PDF in the Knowledge page first, then answer what you can from general knowledge.

User Query:
{query}
"""
    else:
        print("No retrieval needed. Direct model response.")
        enriched_prompt = f"""
{SYSTEM_INSTRUCTION}

User Query:
{query}

Provide a structured and analytical response.
"""

    response = generate_response(enriched_prompt)

    log_interaction(
        query=query,
        response=response,
        model_used=selected_model,
        retrieval_used=retrieval_used,
    )

    update_skill_progress(query)
    return escalate_response(response, query)
