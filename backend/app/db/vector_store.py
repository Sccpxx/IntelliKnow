import chromadb
from chromadb.api import ClientAPI

from app.config import settings

_client: ClientAPI | None = None


def get_chroma_client() -> ClientAPI:
    """获取 ChromaDB 持久化客户端（单例）"""
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
    return _client


def get_collection():
    """获取文档块 Collection"""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=settings.chroma_collection_name,
        metadata={"hnsw:space": "cosine"},
    )
