# ruff: noqa: B008
"""Vocabulary endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from app.domains.auth.dependencies import require_active_user
from app.domains.auth.models import User
from app.domains.vocabulary.dependencies import get_vocabulary_service
from app.domains.vocabulary.schemas import (
    VocabularyCreateRequest,
    VocabularyResponse,
    VocabularyUpdateRequest,
)
from app.domains.vocabulary.services import VocabularyService

router = APIRouter()


@router.post("", response_model=VocabularyResponse, status_code=status.HTTP_201_CREATED)
async def create_vocabulary(
    payload: VocabularyCreateRequest,
    current_user: User = Depends(require_active_user),
    service: VocabularyService = Depends(get_vocabulary_service),
) -> VocabularyResponse:
    vocabulary = await service.create(current_user.id, payload)
    return VocabularyResponse.model_validate(vocabulary)


@router.get("", response_model=list[VocabularyResponse])
async def list_vocabulary(
    current_user: User = Depends(require_active_user),
    service: VocabularyService = Depends(get_vocabulary_service),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    level: str | None = Query(default=None, min_length=1, max_length=20),
    search: str | None = Query(default=None, min_length=1, max_length=120),
) -> list[VocabularyResponse]:
    entries = await service.list(current_user.id, limit, offset, level, search)
    return [VocabularyResponse.model_validate(entry) for entry in entries]


@router.get("/{vocabulary_id}", response_model=VocabularyResponse)
async def get_vocabulary(
    vocabulary_id: UUID,
    current_user: User = Depends(require_active_user),
    service: VocabularyService = Depends(get_vocabulary_service),
) -> VocabularyResponse:
    vocabulary = await service.get_by_id(current_user.id, vocabulary_id)
    return VocabularyResponse.model_validate(vocabulary)


@router.patch("/{vocabulary_id}", response_model=VocabularyResponse)
async def update_vocabulary(
    vocabulary_id: UUID,
    payload: VocabularyUpdateRequest,
    current_user: User = Depends(require_active_user),
    service: VocabularyService = Depends(get_vocabulary_service),
) -> VocabularyResponse:
    vocabulary = await service.update(current_user.id, vocabulary_id, payload)
    return VocabularyResponse.model_validate(vocabulary)


@router.delete("/{vocabulary_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vocabulary(
    vocabulary_id: UUID,
    current_user: User = Depends(require_active_user),
    service: VocabularyService = Depends(get_vocabulary_service),
) -> None:
    await service.delete(current_user.id, vocabulary_id)
