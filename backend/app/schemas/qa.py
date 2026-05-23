from pydantic import BaseModel


class QuestionRequest(BaseModel):
    question: str
    category_ids: list[int] | None = None
    top_k: int = 3


class SearchChunk(BaseModel):
    chunk_id: str
    document_id: int
    category_id: int = 0
    category_name: str = ""
    text: str
    score: float


class SearchResponse(BaseModel):
    question: str
    chunks: list[SearchChunk]


class AnswerResponse(BaseModel):
    question: str
    answer: str
    sources: list[SearchChunk]
