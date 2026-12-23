from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from src import security, services
from src.database import get_session
from src.schemas import ErrorOut, TokenOut, UserIn, UserOut

router = APIRouter(prefix="/auth", tags=["auth"])
Session = Annotated[AsyncSession, Depends(get_session)]


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=UserOut,
    summary="Cadastrar usuário",
    responses={409: {"model": ErrorOut, "description": "Nome de usuário já cadastrado"}},
)
async def register(data: UserIn, session: Session):
    user = await services.register_user(session, data.username, data.password)
    return UserOut(id=user.id, username=user.username)


@router.post(
    "/login",
    response_model=TokenOut,
    summary="Entrar e receber o token JWT",
    responses={401: {"model": ErrorOut, "description": "Usuário ou senha incorretos"}},
)
async def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], session: Session):
    user = await services.authenticate(session, form.username, form.password)
    return TokenOut(access_token=security.create_access_token(user.id))
