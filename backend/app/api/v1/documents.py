from fastapi import APIRouter, UploadFile, File, Depends, Form, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.document.repository import DocumentRepository
from app.modules.document.service import DocumentService
from app.schemas.document import DocumentResponse, DocumentListResponse, UploadResponse

router = APIRouter()

_repository = DocumentRepository()
_service = DocumentService()


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    category_id: int | None = Form(None),
    db: AsyncSession = Depends(get_db),
):
    """上传文档：保存文件 → 解析 → 分块 → 向量化 → 入库"""
    allowed_types = ("pdf", "md", "markdown", "txt", "docx", "doc")
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件类型: {ext}，支持: {', '.join(allowed_types)}",
        )

    # 检查文件大小
    content = await file.read()
    max_bytes = 50 * 1024 * 1024  # 50MB
    if len(content) > max_bytes:
        raise HTTPException(status_code=400, detail="文件大小超过 50MB 限制")
    await file.seek(0)

    result = await _service.upload(db, file, category_id)
    if result["status"] == "error":
        raise HTTPException(status_code=500, detail=result.get("error", "处理失败"))
    return result


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: int | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """获取文档列表（分页 + 按分类筛选）"""
    items, total = await _repository.list(db, page, page_size, category_id)
    return DocumentListResponse(total=total, items=items)


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
):
    """获取文档详情"""
    doc = await _repository.get_by_id(db, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="文档不存在")
    return doc


@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
):
    """删除文档（元数据 + 向量 + 文件）"""
    success = await _service.delete_document(db, document_id)
    if not success:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"detail": "删除成功"}
