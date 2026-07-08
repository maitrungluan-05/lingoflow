"""Vocabulary service unit tests."""

from uuid import UUID, uuid4

import pytest

from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.domains.vocabulary.models import Vocabulary
from app.domains.vocabulary.repositories import VocabularyRepository
from app.domains.vocabulary.schemas import VocabularyCreateRequest, VocabularyUpdateRequest
from app.domains.vocabulary.services import VocabularyService


class InMemoryVocabularyRepository(VocabularyRepository):
    def __init__(self) -> None:
        self.items: dict[UUID, Vocabulary] = {}
        self.list_args: tuple[UUID, int, int, str | None, str | None] | None = None

    async def create(self, vocabulary: Vocabulary) -> Vocabulary:
        vocabulary.id = uuid4()
        self.items[vocabulary.id] = vocabulary
        return vocabulary

    async def get_by_id(self, vocabulary_id: UUID) -> Vocabulary | None:
        return self.items.get(vocabulary_id)

    async def pagination(
        self,
        user_id: UUID,
        limit: int,
        offset: int,
        level: str | None = None,
        search: str | None = None,
    ) -> list[Vocabulary]:
        self.list_args = (user_id, limit, offset, level, search)
        values = [item for item in self.items.values() if item.user_id == user_id]
        if level is not None:
            values = [item for item in values if item.level == level]
        if search is not None:
            values = [item for item in values if search.lower() in item.word.lower()]
        return values[offset : offset + limit]

    async def update(self, vocabulary: Vocabulary) -> Vocabulary:
        self.items[vocabulary.id] = vocabulary
        return vocabulary

    async def delete(self, vocabulary: Vocabulary) -> None:
        del self.items[vocabulary.id]


def _entry(user_id: UUID, word: str = "hello") -> Vocabulary:
    return Vocabulary(
        id=uuid4(),
        user_id=user_id,
        word=word,
        phonetic=None,
        meaning="greeting",
        example=None,
        level="beginner",
    )


@pytest.mark.asyncio
async def test_create_vocabulary_assigns_owner(user_id: UUID):
    repository = InMemoryVocabularyRepository()
    service = VocabularyService(repository)

    created = await service.create(
        user_id,
        VocabularyCreateRequest(word="Hello", meaning="Greeting", level="beginner"),
    )

    assert created.user_id == user_id
    assert created.word == "Hello"


@pytest.mark.asyncio
async def test_update_rejects_non_owner(user_id: UUID):
    repository = InMemoryVocabularyRepository()
    service = VocabularyService(repository)
    vocabulary = _entry(uuid4())
    repository.items[vocabulary.id] = vocabulary

    with pytest.raises(AuthorizationError):
        await service.update(
            user_id,
            vocabulary.id,
            VocabularyUpdateRequest(meaning="changed"),
        )


@pytest.mark.asyncio
async def test_update_requires_existing_entry(user_id: UUID):
    service = VocabularyService(InMemoryVocabularyRepository())

    with pytest.raises(NotFoundError):
        await service.get_by_id(user_id, uuid4())


@pytest.mark.asyncio
async def test_update_requires_payload_field(user_id: UUID):
    repository = InMemoryVocabularyRepository()
    service = VocabularyService(repository)
    vocabulary = _entry(user_id)
    repository.items[vocabulary.id] = vocabulary

    with pytest.raises(ValidationError):
        await service.update(user_id, vocabulary.id, VocabularyUpdateRequest())


@pytest.mark.asyncio
async def test_list_forwards_pagination_level_and_search(user_id: UUID):
    repository = InMemoryVocabularyRepository()
    service = VocabularyService(repository)

    await service.list(user_id, limit=10, offset=5, level="beginner", search="HELLO")

    assert repository.list_args == (user_id, 10, 5, "beginner", "HELLO")


@pytest.mark.asyncio
async def test_delete_removes_owner_entry(user_id: UUID):
    repository = InMemoryVocabularyRepository()
    service = VocabularyService(repository)
    vocabulary = _entry(user_id)
    repository.items[vocabulary.id] = vocabulary

    await service.delete(user_id, vocabulary.id)

    assert vocabulary.id not in repository.items
