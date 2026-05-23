from datetime import datetime

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    filename: str
    title: str
    file_size: int
    file_type: str
    category_id: int | None
    category_name: str | None = None
    status: str
    chunk_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    total: int
    items: list[DocumentResponse]


class UploadResponse(BaseModel):
    id: int
    status: str
    chunk_count: int = 0
    error: str | None = None
