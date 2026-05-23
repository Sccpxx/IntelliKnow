from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from app.modules.qa.service import QAService
from app.schemas.qa import QuestionRequest, SearchResponse

router = APIRouter()

_service = QAService()


@router.post("/ask")
async def ask_question(request: QuestionRequest):
    """智能问答（流式响应）"""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    async def generate():
        async for token in _service.ask(
            question=request.question,
            category_ids=request.category_ids,
            top_k=request.top_k,
        ):
            yield token

    return StreamingResponse(
        generate(),
        media_type="text/plain; charset=utf-8",
        headers={"X-Content-Type-Options": "nosniff"},
    )


@router.post("/search", response_model=SearchResponse)
async def search_chunks(request: QuestionRequest):
    """检索相关文本块（不含 LLM，用于调试和预览）"""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    chunks = await _service.search(
        question=request.question,
        category_ids=request.category_ids,
        top_k=request.top_k,
    )

    return SearchResponse(question=request.question, chunks=chunks)
