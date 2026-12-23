from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.database import Base, engine
from src.exceptions import (
    AccountNotFoundError,
    BusinessError,
    InsufficientFundsError,
    InvalidCredentialsError,
    UsernameTakenError,
)
from src.routers import accounts, auth

STATUS_BY_ERROR = {
    AccountNotFoundError: status.HTTP_404_NOT_FOUND,
    InsufficientFundsError: status.HTTP_409_CONFLICT,
    UsernameTakenError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="API Bancária Assíncrona",
    version="1.0.0",
    summary="Depósitos, saques e extrato de contas correntes.",
    description=(
        "1. Cadastre um usuário em `/auth/register`.\n"
        "2. Clique em **Authorize** e entre com usuário e senha.\n"
        "3. Abra uma conta, deposite, saque e consulte o extrato.\n\n"
        "Valores são em reais e voltam como texto (ex.: `\"10.50\"`) para não perder precisão."
    ),
    openapi_tags=[
        {"name": "auth", "description": "Cadastro e login."},
        {"name": "accounts", "description": "Contas correntes do usuário autenticado."},
        {"name": "transactions", "description": "Depósitos, saques e extrato."},
    ],
    redoc_url=None,
    lifespan=lifespan,
)
app.include_router(auth.router)
app.include_router(accounts.router)


@app.exception_handler(BusinessError)
async def handle_business_error(_request: Request, error: BusinessError) -> JSONResponse:
    code = STATUS_BY_ERROR.get(type(error), status.HTTP_400_BAD_REQUEST)
    headers = {"WWW-Authenticate": "Bearer"} if code == status.HTTP_401_UNAUTHORIZED else None
    return JSONResponse({"detail": str(error)}, status_code=code, headers=headers)
