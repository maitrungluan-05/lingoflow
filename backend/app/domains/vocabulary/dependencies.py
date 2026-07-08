# ruff: noqa: B008
"""FastAPI dependencies for vocabulary."""

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.vocabulary.repositories import VocabularyRepository
from app.domains.vocabulary.services import VocabularyService
from app.infrastructure.database.session import get_db_session


def get_vocabulary_repository(
    db: AsyncSession = Depends(get_db_session),
) -> VocabularyRepository:
    return VocabularyRepository(db)


def get_vocabulary_service(
    repository: VocabularyRepository = Depends(get_vocabulary_repository),
) -> VocabularyService:
    return VocabularyService(repository)
