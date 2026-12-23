import os
import tempfile
from pathlib import Path

# Precisa vir antes de importar a aplicação: os testes usam um banco descartável.
_tmp = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{Path(_tmp.name) / 'test.db'}"
os.environ["SECRET_KEY"] = "chave-somente-para-testes-nao-usar-em-producao"

import pytest  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from src.database import Base, engine  # noqa: E402
from src.main import app  # noqa: E402


@pytest.fixture
async def client():
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:
        yield http
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await engine.dispose()


async def login(client: AsyncClient, username: str, password: str = "senha-forte-123") -> dict:
    await client.post("/auth/register", json={"username": username, "password": password})
    response = await client.post("/auth/login", data={"username": username, "password": password})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
async def headers(client):
    return await login(client, "ana")


@pytest.fixture
async def account_id(client, headers):
    response = await client.post("/accounts", json={"initial_deposit": "100.00"}, headers=headers)
    return response.json()["id"]
