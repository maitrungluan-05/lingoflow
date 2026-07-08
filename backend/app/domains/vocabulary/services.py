"""Vocabulary service."""

from uuid import UUID

from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.domains.vocabulary.models import Vocabulary
from app.domains.vocabulary.repositories import VocabularyRepository
from app.domains.vocabulary.schemas import VocabularyCreateRequest, VocabularyUpdateRequest


class VocabularyService:
    def __init__(self, repository: VocabularyRepository) -> None:
        self._repository = repository

    async def create(self, user_id: UUID, request: VocabularyCreateRequest) -> Vocabulary:
        vocabulary = Vocabulary(user_id=user_id, **request.model_dump())
        return await self._repository.create(vocabulary)

    async def get_by_id(self, user_id: UUID, vocabulary_id: UUID) -> Vocabulary:
        vocabulary = await self._repository.get_by_id(vocabulary_id)
        return self._require_owner(vocabulary, user_id)

    async def list(
        self,
        user_id: UUID,
        limit: int,
        offset: int,
        level: str | None = None,
        search: str | None = None,
    ) -> list[Vocabulary]:
        self._validate_pagination(limit, offset)
        if search is not None and not search.strip():
            search = None
        return await self._repository.pagination(user_id, limit, offset, level, search)

    async def update(
        self, user_id: UUID, vocabulary_id: UUID, request: VocabularyUpdateRequest
    ) -> Vocabulary:
        vocabulary = await self._repository.get_by_id(vocabulary_id)
        vocabulary = self._require_owner(vocabulary, user_id)
        data = request.model_dump(exclude_unset=True)
        if not data:
            raise ValidationError("At least one field must be provided.")
        for field, value in data.items():
            setattr(vocabulary, field, value)
        return await self._repository.update(vocabulary)

    async def delete(self, user_id: UUID, vocabulary_id: UUID) -> None:
        vocabulary = await self._repository.get_by_id(vocabulary_id)
        vocabulary = self._require_owner(vocabulary, user_id)
        await self._repository.delete(vocabulary)

    @staticmethod
    def _validate_pagination(limit: int, offset: int) -> None:
        if limit < 1 or limit > 100:
            raise ValidationError("Limit must be between 1 and 100.")
        if offset < 0:
            raise ValidationError("Offset must be greater than or equal to 0.")

    @staticmethod
    def _require_owner(vocabulary: Vocabulary | None, user_id: UUID) -> Vocabulary:
        if vocabulary is None:
            raise NotFoundError("Vocabulary entry was not found.")
        if vocabulary.user_id != user_id:
            raise AuthorizationError("You do not have permission to access this vocabulary entry.")
        return vocabulary
