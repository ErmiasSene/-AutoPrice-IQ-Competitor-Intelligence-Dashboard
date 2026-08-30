"""Product vector store with automatic local fallback.

- Uses Pinecone when BOTH PINECONE_API_KEY and OPENAI_API_KEY are set.
- Otherwise falls back to local Chroma + HuggingFace embeddings (no accounts needed).
"""
import os
from typing import List, Dict, Any

from dotenv import load_dotenv

load_dotenv()  # read .env before anything else

from langchain_core.documents import Document
import structlog

logger = structlog.get_logger()

USE_PINECONE = bool(
    os.getenv("PINECONE_API_KEY", "").strip()
    and os.getenv("OPENAI_API_KEY", "").strip()
)


def _build_embeddings():
    if USE_PINECONE:
        from langchain_openai import OpenAIEmbeddings
        logger.info("embeddings_backend", backend="openai")
        return OpenAIEmbeddings(model="text-embedding-3-small")

    from langchain_huggingface import HuggingFaceEmbeddings
    logger.info("embeddings_backend", backend="local-huggingface")
    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def _build_store(embeddings):
    if USE_PINECONE:
        from pinecone import Pinecone, ServerlessSpec
        from langchain_pinecone import PineconeVectorStore

        index_name = os.getenv("PINECONE_INDEX_NAME", "autoprice-products")
        pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
        if index_name not in pc.list_indexes().names():
            pc.create_index(
                name=index_name,
                dimension=1536,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )
        logger.info("vector_backend", backend="pinecone", index=index_name)
        return PineconeVectorStore(index=pc.Index(index_name), embedding=embeddings)

    from langchain_chroma import Chroma
    logger.info("vector_backend", backend="local-chroma")
    return Chroma(
        collection_name="autoprice-products",
        embedding_function=embeddings,
        persist_directory="./chroma_db",
    )


class ProductVectorStore:
    """Manages product embeddings for semantic competitor matching."""

    def __init__(self):
        self.embeddings = _build_embeddings()
        self.vectorstore = _build_store(self.embeddings)

    def _create_product_text(self, product: Dict[str, Any]) -> str:
        parts = [
            product.get("name", ""),
            product.get("brand", ""),
            product.get("category", ""),
            str(product.get("description", ""))[:500],
        ]
        return " ".join(filter(None, parts))

    async def upsert_product(self, product: Dict[str, Any]):
        try:
            doc = Document(
                page_content=self._create_product_text(product),
                metadata={
                    "product_id": product["id"],
                    "sku": product.get("sku", ""),
                    "name": product.get("name", ""),
                    "brand": product.get("brand", ""),
                    "category": product.get("category", ""),
                    "current_price": product.get("current_price", 0),
                },
            )
            self.vectorstore.add_documents([doc], ids=[product["id"]])
            logger.info("product_upserted", product_id=product["id"])
        except Exception as e:
            logger.error("upsert_failed", product_id=product.get("id"), error=str(e))
            raise

    async def find_similar_products(self, query_text: str, k: int = 5) -> List[Dict[str, Any]]:
        try:
            results = self.vectorstore.similarity_search_with_score(query_text, k=k)
            matches = [
                {
                    "product_id": doc.metadata.get("product_id"),
                    "name": doc.metadata.get("name"),
                    "sku": doc.metadata.get("sku"),
                    "similarity_score": float(score),
                    "metadata": doc.metadata,
                }
                for doc, score in results
            ]
            logger.info("similar_products_found", count=len(matches))
            return matches
        except Exception as e:
            logger.error("similarity_search_failed", error=str(e))
            return []

    async def delete_product(self, product_id: str):
        try:
            self.vectorstore.delete(ids=[product_id])
            logger.info("product_deleted", product_id=product_id)
        except Exception as e:
            logger.error("delete_failed", product_id=product_id, error=str(e))