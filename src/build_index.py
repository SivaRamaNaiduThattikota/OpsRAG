"""
OpsRAG index builder.
Embeds each clean Q&A record and stores it in a local ChromaDB collection
for fast similarity search.
Run:  python src/build_index.py
"""

import pandas as pd
from sentence_transformers import SentenceTransformer
import chromadb

# ---- config ----
CLEAN_PATH = "data/clean/opsrag_clean.parquet"
CHROMA_DIR = "chroma_db"
COLLECTION_NAME = "opsrag"
EMBED_MODEL = "all-MiniLM-L6-v2"
BATCH_SIZE = 256             # how many docs to embed at once


def build_combined_text(row) -> str:
    """Text we actually embed: question + answer combined for max recall."""
    return f"{row['q_text']} {row['a_text']}"


def main():
    # 1. load clean data
    df = pd.read_parquet(CLEAN_PATH)
    print(f"[load] {len(df):,} clean records")

    # 2. load the embedding model (downloads once, then cached locally)
    print(f"[model] loading {EMBED_MODEL} ...")
    model = SentenceTransformer(EMBED_MODEL)

    # 3. set up a persistent local ChromaDB
    client = chromadb.PersistentClient(path=CHROMA_DIR)
    # start fresh if it already exists
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}   # use cosine similarity
    )

    # 4. build the text to embed
    df["combined"] = df.apply(build_combined_text, axis=1)

    # 5. embed + add in batches (memory-friendly on 16GB)
    texts = df["combined"].tolist()
    ids = df["QuestionId"].astype(str).tolist()
    metadatas = df[["q_text", "a_text", "Tags",
                    "QuestionScore", "AnswerScore"]].to_dict("records")

    total = len(texts)
    for start in range(0, total, BATCH_SIZE):
        end = min(start + BATCH_SIZE, total)
        batch_emb = model.encode(
            texts[start:end],
            show_progress_bar=False,
            convert_to_numpy=True
        ).tolist()
        collection.add(
            ids=ids[start:end],
            embeddings=batch_emb,
            documents=texts[start:end],
            metadatas=metadatas[start:end],
        )
        print(f"[embed] {end:,}/{total:,}")

    print(f"[done] collection '{COLLECTION_NAME}' now has {collection.count():,} docs")


if __name__ == "__main__":
    main()