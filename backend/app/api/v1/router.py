from fastapi import APIRouter

from app.api.v1 import documents, qa, categories

router = APIRouter()
router.include_router(documents.router, prefix="/documents", tags=["文档管理"])
router.include_router(qa.router, prefix="/qa", tags=["智能问答"])
router.include_router(categories.router, prefix="/categories", tags=["分类管理"])
