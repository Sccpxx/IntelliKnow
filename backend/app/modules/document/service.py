"""文档管理业务编排层"""

import os
import uuid
from pathlib import Path

import aiofiles
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.modules.document.parser import DocumentParser
from app.modules.document.chunker import TextChunker
from app.modules.document.embedder import Embedder
from app.modules.document.repository import DocumentRepository
from app.db.vector_store import get_collection
from app.db.session import async_session_factory


class DocumentService:
    """文档上传全流程编排"""

    def __init__(self):
        self.parser = DocumentParser()
        self.chunker = TextChunker()
        self.embedder = Embedder()
        self.repository = DocumentRepository()

    @staticmethod
    def _get_file_type(filename: str) -> str:
        ext = Path(filename).suffix.lower().lstrip(".")
        return ext

    @staticmethod
    def _generate_stored_name(original_filename: str) -> str:
        ext = Path(original_filename).suffix
        return f"{uuid.uuid4().hex}{ext}"

    async def upload(
        self,
        db: AsyncSession,
        file: UploadFile,
        category_id: int | None = None,
    ) -> dict:
        file_type = self._get_file_type(file.filename)
        stored_name = self._generate_stored_name(file.filename)
        stored_path = os.path.join(settings.upload_dir, stored_name)

        file_size = 0
        try:
            # 1. 保存文件到磁盘
            os.makedirs(settings.upload_dir, exist_ok=True)
            content = await file.read()
            file_size = len(content)
            async with aiofiles.open(stored_path, "wb") as f:
                await f.write(content)
        except Exception:
            doc = await self.repository.create(
                db,
                filename=file.filename,
                title=Path(file.filename).stem,
                file_path="",
                file_size=0,
                file_type=file_type,
                category_id=category_id,
                status="error",
            )
            return {"id": doc.id, "status": "error", "error": "文件保存失败"}

        # 2. 创建元数据记录
        doc = await self.repository.create(
            db,
            filename=file.filename,
            title=Path(file.filename).stem,
            file_path=stored_path,
            file_size=file_size,
            file_type=file_type,
            category_id=category_id,
            status="processing",
        )

        try:
            # 3. 解析文本
            text = await self.parser.parse(stored_path, file_type)
            if not text.strip():
                raise ValueError("未能从文件中提取到任何文本内容")

            # 4. 分块
            chunks = self.chunker.split(text)
            if not chunks:
                raise ValueError("文本分块结果为空")

            # 5. 向量化
            embeddings = self.embedder.embed(chunks)

            # 6. 查询分类名称（用于 ChromaDB 元数据）
            category_name = None
            if category_id:
                from app.models.category import Category
                cat = await db.get(Category, category_id)
                if cat:
                    category_name = cat.name

            # 7. 存入 ChromaDB（绑定 document_id 和 category_id）
            collection = get_collection()
            chunk_ids = [
                f"doc_{doc.id}_chunk_{i}" for i in range(len(chunks))
            ]
            metadatas = [
                {
                    "document_id": doc.id,
                    "category_id": category_id or 0,
                    "category_name": category_name or "",
                    "chunk_index": i,
                }
                for i in range(len(chunks))
            ]
            collection.add(
                ids=chunk_ids,
                documents=chunks,
                embeddings=embeddings,
                metadatas=metadatas,
            )

            # 8. 更新状态为 done
            await self.repository.update(
                db, doc.id, status="done", chunk_count=len(chunks)
            )

        except Exception as e:
            await self.repository.update(db, doc.id, status="error")
            return {"id": doc.id, "status": "error", "error": str(e)}

        return {"id": doc.id, "status": "done", "chunk_count": len(chunks)}

    async def delete_document(self, db: AsyncSession, document_id: int) -> bool:
        doc = await self.repository.get_by_id(db, document_id)
        if doc is None:
            return False

        # 1. 删除 ChromaDB 向量
        collection = get_collection()
        try:
            collection.delete(where={"document_id": document_id})
        except Exception:
            pass

        # 2. 删除磁盘文件
        if doc.file_path and os.path.isfile(doc.file_path):
            try:
                os.remove(doc.file_path)
            except OSError:
                pass

        # 3. 删除元数据记录
        return await self.repository.delete(db, document_id)
