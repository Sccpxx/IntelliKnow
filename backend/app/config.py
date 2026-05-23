import os
from pathlib import Path

from pydantic_settings import BaseSettings

# 项目根目录（backend/），所有相对路径基于此
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # App
    app_name: str = "智域 (IntelliKnow)"
    app_version: str = "0.1.0"
    debug: bool = True

    # Database
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR / 'data' / 'intelliknow.db'}"

    # ChromaDB
    chroma_persist_dir: str = str(BASE_DIR / "data" / "chroma")
    chroma_collection_name: str = "document_chunks"

    # Embedding
    embedding_model: str = "BAAI/bge-small-zh-v1.5"
    hf_endpoint: str = "https://hf-mirror.com"

    # LLM
    llm_api_key: str = "填自己的api_key"
    llm_api_base: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseek-chat"

    # File upload
    upload_dir: str = str(BASE_DIR / "data" / "uploads")
    max_upload_size_mb: int = 50

    # Chunking
    chunk_size: int = 500
    chunk_overlap: int = 50

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# 确保 data 目录存在
(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)

# 在导入 sentence-transformers 之前设置 HF 镜像，否则 HuggingFace 不可访问
os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)
