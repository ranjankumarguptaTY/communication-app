"""Dictionary endpoint."""

from typing import Annotated

from fastapi import APIRouter, Path, Request

from app.api.deps import CurrentUser
from app.core.rate_limit import limiter
from app.modules.dictionary import service
from app.modules.dictionary.schemas import DictionaryEntryOut

router = APIRouter(prefix="/dictionary", tags=["dictionary"])


@router.get("/{word}", response_model=DictionaryEntryOut)
@limiter.limit("60/minute")
async def lookup(
    request: Request, word: Annotated[str, Path(max_length=40)], _: CurrentUser
) -> DictionaryEntryOut:
    return await service.lookup(word)
