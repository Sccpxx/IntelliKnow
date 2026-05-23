"""问答业务编排层"""

import json
from typing import AsyncGenerator

from app.modules.document.embedder import Embedder
from app.modules.qa.retriever import Retriever
from app.modules.qa.llm_client import LLMClient
from app.modules.qa.prompt import SYSTEM_PROMPT, USER_PROMPT_TEMPLATE


class QAService:
    """问答全流程编排：向量化 → 检索 → 拼 Prompt → 流式生成"""

    def __init__(self):
        self.embedder = Embedder()
        self.retriever = Retriever()
        self.llm_client = LLMClient()

    def _build_context(self, chunks: list[dict]) -> str:
        """将检索到的文本块拼接为上下文字符串"""
        parts = []
        for i, chunk in enumerate(chunks, 1):
            doc_id = chunk.get("document_id", "未知")
            parts.append(f"[来源文档 ID: {doc_id}]\n{chunk['text']}")
        return "\n\n---\n\n".join(parts)

    def _format_sources(self, chunks: list[dict]) -> list[dict]:
        return [
            {
                "chunk_id": c["chunk_id"],
                "document_id": c["document_id"],
                "category_id": c.get("category_id", 0),
                "category_name": c.get("category_name", ""),
                "text": c["text"][:200],
                "score": c["score"],
            }
            for c in chunks
        ]

    async def ask(
        self,
        question: str,
        category_ids: list[int] | None = None,
        top_k: int = 3,
    ) -> AsyncGenerator[str, None]:
        # 1. 问题向量化
        query_embedding = self.embedder.embed_query(question)

        # 2. 检索相关文本块
        chunks = self.retriever.search(
            query_embedding=query_embedding,
            category_ids=category_ids,
            top_k=top_k,
        )

        # 3. 拼接 Prompt
        context = self._build_context(chunks) if chunks else "暂无相关文档。"
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT_TEMPLATE.format(
                context=context, question=question
            )},
        ]

        # 4. 流式生成并透传
        async for token in self.llm_client.generate_stream(messages):
            yield token

        # 5. 在流末尾发送来源标记（前端可用特殊前缀解析）
        if chunks:
            sources_json = "\n\n<!-- SOURCES:" + json.dumps(self._format_sources(chunks), ensure_ascii=False) + "-->"
            yield sources_json

    async def search(
        self,
        question: str,
        category_ids: list[int] | None = None,
        top_k: int = 3,
    ) -> list[dict]:
        """纯检索，不调用 LLM"""
        query_embedding = self.embedder.embed_query(question)
        return self.retriever.search(
            query_embedding=query_embedding,
            category_ids=category_ids,
            top_k=top_k,
        )
