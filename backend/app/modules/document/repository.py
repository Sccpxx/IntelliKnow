"""文档元数据持久化层"""

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.models.document import Document


class DocumentRepository:
    """文档元数据 CRUD"""

    async def create(self, db: AsyncSession, **kwargs) -> Document:
        doc = Document(**kwargs)
        db.add(doc)
        await db.commit()
        await db.refresh(doc)
        return doc

    async def get_by_id(self, db: AsyncSession, document_id: int) -> Document | None:
        result = await db.execute(
            select(Document).options(joinedload(Document.category)).where(Document.id == document_id)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        db: AsyncSession,
        page: int = 1,
        page_size: int = 20,
        category_id: int | None = None,
    ) -> tuple[list[Document], int]:
        query = select(Document).options(joinedload(Document.category))
        count_query = select(func.count(Document.id))

        if category_id is not None:
            query = query.where(Document.category_id == category_id)
            count_query = count_query.where(Document.category_id == category_id)

        total = (await db.execute(count_query)).scalar() or 0
        items = (
            await db.execute(
                query.order_by(Document.created_at.desc()).offset(
                    (page - 1) * page_size
                ).limit(page_size)
            )
        ).scalars().all()

        return list(items), total

    async def update(self, db: AsyncSession, document_id: int, **kwargs) -> Document | None:
        doc = await self.get_by_id(db, document_id)
        if doc is None:
            return None
        for key, value in kwargs.items():
            if hasattr(doc, key):
                setattr(doc, key, value)
        await db.commit()
        await db.refresh(doc)
        return doc

    async def delete(self, db: AsyncSession, document_id: int) -> bool:
        doc = await self.get_by_id(db, document_id)
        if doc is None:
            return False
        await db.delete(doc)
        await db.commit()
        return True
