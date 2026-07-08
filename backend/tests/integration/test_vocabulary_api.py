"""Vocabulary route integration tests."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.api.v1.domains.vocabulary import router
from app.domains.auth.dependencies import require_active_user
from app.domains.vocabulary.dependencies import get_vocabulary_service
from app.domains.vocabulary.models import Vocabulary


class RecordingVocabularyService:
    def __init__(self, user_id: UUID) -> None:
        now = datetime.now(UTC)
        self.entry = Vocabulary(
            id=uuid4(),
            user_id=user_id,
            word="hello",
            phonetic="həˈləʊ",
            meaning="greeting",
            example="hello world",
            level="beginner",
            created_at=now,
            updated_at=now,
        )
        self.deleted: tuple[UUID, UUID] | None = None
        self.list_args: tuple[UUID, int, int, str | None, str | None] | None = None

    async def create(self, user_id, request):
        self.entry.user_id = user_id
        self.entry.word = request.word
        self.entry.meaning = request.meaning
        self.entry.level = request.level
        return self.entry

    async def list(self, user_id, limit, offset, level=None, search=None):
        self.list_args = (user_id, limit, offset, level, search)
        return [self.entry]

    async def get_by_id(self, user_id, vocabulary_id):
        self.entry.id = vocabulary_id
        return self.entry

    async def update(self, user_id, vocabulary_id, request):
        self.entry.id = vocabulary_id
        if request.word is not None:
            self.entry.word = request.word
        return self.entry

    async def delete(self, user_id, vocabulary_id):
        self.deleted = (user_id, vocabulary_id)


@pytest.fixture
def vocabulary_app(user_id: UUID):
    app = FastAPI()
    app.include_router(router, prefix="/vocabulary")
    user = SimpleNamespace(id=user_id, is_active=True)
    service = RecordingVocabularyService(user_id)
    app.dependency_overrides[require_active_user] = lambda: user
    app.dependency_overrides[get_vocabulary_service] = lambda: service
    return app, service


@pytest.mark.asyncio
async def test_create_vocabulary_returns_created(vocabulary_app):
    app, _ = vocabulary_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/vocabulary",
            json={"word": "hello", "meaning": "greeting", "level": "beginner"},
        )

    assert response.status_code == 201
    assert response.json()["word"] == "hello"


@pytest.mark.asyncio
async def test_list_vocabulary_passes_filters(vocabulary_app, user_id: UUID):
    app, service = vocabulary_app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/vocabulary?limit=10&offset=2&level=beginner&search=HELLO")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert service.list_args == (user_id, 10, 2, "beginner", "HELLO")


@pytest.mark.asyncio
async def test_get_vocabulary_returns_entry(vocabulary_app):
    app, _ = vocabulary_app
    vocabulary_id = uuid4()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(f"/vocabulary/{vocabulary_id}")

    assert response.status_code == 200
    assert response.json()["id"] == str(vocabulary_id)


@pytest.mark.asyncio
async def test_update_vocabulary_returns_entry(vocabulary_app):
    app, _ = vocabulary_app
    vocabulary_id = uuid4()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.patch(f"/vocabulary/{vocabulary_id}", json={"word": "hi"})

    assert response.status_code == 200
    assert response.json()["word"] == "hi"


@pytest.mark.asyncio
async def test_delete_vocabulary_returns_no_content(vocabulary_app, user_id: UUID):
    app, service = vocabulary_app
    vocabulary_id = uuid4()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.delete(f"/vocabulary/{vocabulary_id}")

    assert response.status_code == 204
    assert service.deleted == (user_id, vocabulary_id)
