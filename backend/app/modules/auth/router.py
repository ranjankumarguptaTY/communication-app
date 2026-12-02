"""Auth endpoints. Refresh token lives only in an httpOnly cookie."""

from typing import Annotated

from fastapi import APIRouter, Cookie, Request, Response, status

from app.api.deps import CurrentUser
from app.core.config import get_settings
from app.core.rate_limit import AUTH_LIMIT, limiter
from app.modules.auth import service
from app.modules.auth.schemas import ChangePasswordIn, LoginIn, RegisterIn, TokenOut
from app.modules.users.schemas import MeOut

router = APIRouter(prefix="/auth", tags=["auth"])

REFRESH_COOKIE = "articula_rt"
RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]


def _set_refresh_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        max_age=settings.refresh_token_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path=f"{settings.api_prefix}/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=REFRESH_COOKIE,
        path=f"{settings.api_prefix}/auth",
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(AUTH_LIMIT)
async def register(request: Request, response: Response, body: RegisterIn) -> TokenOut:
    token_out, refresh_token = await service.register(body)
    _set_refresh_cookie(response, refresh_token)
    return token_out


@router.post("/login", response_model=TokenOut)
@limiter.limit(AUTH_LIMIT)
async def login(request: Request, response: Response, body: LoginIn) -> TokenOut:
    token_out, refresh_token = await service.login(body.email, body.password)
    _set_refresh_cookie(response, refresh_token)
    return token_out


@router.post("/refresh", response_model=TokenOut)
@limiter.limit("30/minute")
async def refresh(request: Request, response: Response, token: RefreshCookie = None) -> TokenOut:
    try:
        token_out, refresh_token = await service.refresh(token)
    except Exception:
        _clear_refresh_cookie(response)
        raise
    _set_refresh_cookie(response, refresh_token)
    return token_out


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response, token: RefreshCookie = None) -> Response:
    await service.logout(token)
    response.status_code = status.HTTP_204_NO_CONTENT
    _clear_refresh_cookie(response)
    return response


@router.get("/me", response_model=MeOut)
async def me(user: CurrentUser) -> MeOut:
    return await service.build_me(user)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit(AUTH_LIMIT)
async def change_password(
    request: Request, response: Response, body: ChangePasswordIn, user: CurrentUser
) -> Response:
    await service.change_password(user, body.current_password, body.new_password)
    response.status_code = status.HTTP_204_NO_CONTENT
    _clear_refresh_cookie(response)
    return response
