"""Vocabulary repository."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.elements import ColumnElement

from app.domains.vocabulary.models import Vocabulary


class VocabularyRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, vocabulary: Vocabulary) -> Vocabulary:
        self._session.add(vocabulary)
        await self._session.flush()
        return vocabulary

    async def get_by_id(self, vocabulary_id: UUID) -> Vocabulary | None:
        return await self._session.scalar(select(Vocabulary).where(Vocabulary.id == vocabulary_id))

    async def list(
        self,
        user_id: UUID,
        limit: int,
        offset: int,
        level: str | None = None,
        search: str | None = None,
    ) -> list[Vocabulary]:
        result = await self._session.scalars(
            self._base_list_query(user_id, level, search).limit(limit).offset(offset)
        )
        return list(result)

    async def update(self, vocabulary: Vocabulary) -> Vocabulary:
        await self._session.flush()
        return vocabulary

    async def delete(self, vocabulary: Vocabulary) -> None:
        await self._session.delete(vocabulary)
        await self._session.flush()

    async def search(self, user_id: UUID, query: str, limit: int, offset: int) -> list[Vocabulary]:
        return await self.list(user_id, limit, offset, search=query)

    async def filter_by_level(
        self, user_id: UUID, level: str, limit: int, offset: int
    ) -> list[Vocabulary]:
        return await self.list(user_id, limit, offset, level=level)

    async def pagination(
        self,
        user_id: UUID,
        limit: int,
        offset: int,
        level: str | None = None,
        search: str | None = None,
    ) -> list[Vocabulary]:
        return await self.list(user_id, limit, offset, level=level, search=search)

    @staticmethod
    def _base_list_query(
        user_id: UUID, level: str | None, search: str | None
    ) -> Select[tuple[Vocabulary]]:
        conditions: list[ColumnElement[bool]] = [Vocabulary.user_id == user_id]
        if level is not None:
            conditions.append(Vocabulary.level == level)
        if search:
            normalized = f"%{search.strip().lower()}%"
            conditions.append(func.lower(Vocabulary.word).like(normalized))
        return select(Vocabulary).where(*conditions).order_by(Vocabulary.created_at.desc())
