import os

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None
try:
    import chromadb
except ImportError:
    chromadb = None

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    SentenceTransformer = None


DATASET_PATH = "datasets"
CHROMA_PATH = "data/vector_store"
COLLECTION_NAME = "chandu_docs"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

model = None
client = None
collection = None


def get_embedding_model():
    global model
    if SentenceTransformer is None:
        raise RuntimeError("sentence-transformers is not installed")
    if model is None:
        print("Initializing embedding model...")
        model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return model


def get_collection():
    global client, collection
    if chromadb is None:
        raise RuntimeError("chromadb is not installed")
    if client is None:
        print("Initializing persistent Chroma database...")
        client = chromadb.PersistentClient(path=CHROMA_PATH)
    if collection is None:
        collection = client.get_or_create_collection(name=COLLECTION_NAME)
    return collection


def chunk_text(text, chunk_size=500, overlap=50):
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap

    return chunks


def ingest_pdf(file_path):
    try:
        if PdfReader is None:
            raise RuntimeError("pypdf is not installed")

        reader = PdfReader(file_path)
        text = ""

        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted

        if not text.strip():
            print(f"No readable text in {file_path}")
            return False

        chunks = chunk_text(text)
        embedding_model = get_embedding_model()
        docs_collection = get_collection()

        for i, chunk in enumerate(chunks):
            embedding = embedding_model.encode(chunk).tolist()
            unique_id = f"{file_path}_{i}"

            docs_collection.upsert(
                documents=[chunk],
                embeddings=[embedding],
                ids=[unique_id],
            )

        print(f"Ingested: {file_path}")
        return True

    except Exception as e:
        print(f"Error processing {file_path}")
        print(e)
        return False


def main():
    print("Scanning datasets folder...")

    for root, dirs, files in os.walk(DATASET_PATH):
        for file in files:
            if file.lower().endswith(".pdf"):
                full_path = os.path.join(root, file)
                ingest_pdf(full_path)

    print("Ingestion complete.")


if __name__ == "__main__":
    main()
