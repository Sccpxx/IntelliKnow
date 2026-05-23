"""向量检索模块：ChromaDB 检索 + 元数据过滤"""

from app.db.vector_store import get_collection


class Retriever:
    """带标签过滤的向量检索"""

    def search(
        self,
        query_embedding: list[float],
        category_ids: list[int] | None = None,
        top_k: int = 3,
    ) -> list[dict]:
        """
        向量检索，支持按分类标签过滤

        Returns:
            [{"chunk_id": str, "document_id": int, "text": str, "score": float}, ...]
        """
        collection = get_collection()

        where_filter = None
        if category_ids:
            where_filter = {"category_id": {"$in": category_ids}}

        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        chunks = []
        if results["ids"] and results["ids"][0]:
            for i, chunk_id in enumerate(results["ids"][0]):
                metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                chunks.append({
                    "chunk_id": chunk_id,
                    "document_id": metadata.get("document_id", 0),
                    "category_id": metadata.get("category_id", 0),
                    "category_name": metadata.get("category_name", ""),
                    "text": results["documents"][0][i] if results["documents"] else "",
                    "score": round(1 - results["distances"][0][i], 4),
                })

        return chunks
