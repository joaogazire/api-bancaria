import asyncio
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from src.config import settings
from tests.conftest import login


def url(account_id: int) -> str:
    return f"/accounts/{account_id}/transactions"


async def test_register_and_duplicate(client):
    data = {"username": "bia", "password": "senha-forte-123"}

    first = await client.post("/auth/register", json=data)
    second = await client.post("/auth/register", json=data)

    assert first.status_code == 201
    assert "password" not in first.text
    assert second.status_code == 409


@pytest.mark.parametrize("username", ["ana", "ninguem"])
async def test_wrong_credentials(client, headers, username):
    response = await client.post("/auth/login", data={"username": username, "password": "errada"})

    assert response.status_code == 401


@pytest.mark.parametrize(
    "method, path",
    [("post", "/accounts"), ("get", "/accounts"), ("post", url(1)), ("get", url(1))],
)
async def test_protected_routes_require_token(client, method, path):
    response = await client.request(method, path)

    assert response.status_code == 401


async def test_expired_and_forged_tokens_are_rejected(client, headers):
    past = datetime.now(UTC) - timedelta(minutes=1)
    future = datetime.now(UTC) + timedelta(minutes=5)
    expired = jwt.encode({"sub": "1", "exp": past}, settings.secret_key, algorithm="HS256")
    forged = jwt.encode({"sub": "1", "exp": future}, "x" * 40, algorithm="HS256")

    for token in (expired, forged, "lixo"):
        response = await client.get("/accounts", headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 401


async def test_deposit_withdraw_and_statement(client, headers, account_id):
    deposit = await client.post(
        url(account_id), json={"type": "deposit", "amount": "0.20"}, headers=headers
    )
    withdrawal = await client.post(
        url(account_id), json={"type": "withdrawal", "amount": "50.10"}, headers=headers
    )
    statement = (await client.get(url(account_id), headers=headers)).json()

    assert deposit.status_code == withdrawal.status_code == 201
    assert statement["balance"] == "50.10"
    assert statement["total"] == 3
    assert [(t["type"], t["amount"]) for t in statement["transactions"]] == [
        ("deposit", "100.00"),
        ("deposit", "0.20"),
        ("withdrawal", "50.10"),
    ]
    assert statement["transactions"][0]["created_at"].endswith("Z")


async def test_statement_pagination(client, headers, account_id):
    for _ in range(3):
        await client.post(url(account_id), json={"type": "deposit", "amount": "1"}, headers=headers)

    page = await client.get(url(account_id), params={"limit": 2, "offset": 2}, headers=headers)

    assert page.json()["total"] == 4
    assert len(page.json()["transactions"]) == 2


@pytest.mark.parametrize("kind", ["deposit", "withdrawal"])
@pytest.mark.parametrize("amount", ["-1", "0", "0.001", "NaN", "Infinity", "99999999999"])
async def test_invalid_amounts(client, headers, account_id, kind, amount):
    response = await client.post(
        url(account_id), json={"type": kind, "amount": amount}, headers=headers
    )

    assert response.status_code == 422


async def test_insufficient_funds_changes_nothing(client, headers, account_id):
    response = await client.post(
        url(account_id), json={"type": "withdrawal", "amount": "100.01"}, headers=headers
    )
    statement = (await client.get(url(account_id), headers=headers)).json()

    assert response.status_code == 409
    assert statement["balance"] == "100.00"
    assert statement["total"] == 1


async def test_withdraw_whole_balance(client, headers, account_id):
    response = await client.post(
        url(account_id), json={"type": "withdrawal", "amount": "100"}, headers=headers
    )

    assert response.status_code == 201


async def test_concurrent_withdrawals_never_overdraw(client, headers, account_id):
    responses = await asyncio.gather(
        *(
            client.post(
                url(account_id), json={"type": "withdrawal", "amount": "30"}, headers=headers
            )
            for _ in range(10)
        )
    )
    statement = (await client.get(url(account_id), headers=headers)).json()

    assert sorted(r.status_code for r in responses) == [201] * 3 + [409] * 7
    assert statement["balance"] == "10.00"
    assert statement["total"] == 4


async def test_other_users_account_is_hidden(client, account_id):
    intruder = await login(client, "caio")

    read = await client.get(url(account_id), headers=intruder)
    write = await client.post(
        url(account_id), json={"type": "withdrawal", "amount": "1"}, headers=intruder
    )

    assert read.status_code == write.status_code == 404
    assert (await client.get("/accounts", headers=intruder)).json() == []


async def test_missing_account(client, headers):
    response = await client.post(
        url(999), json={"type": "deposit", "amount": "1"}, headers=headers
    )

    assert response.status_code == 404


async def test_openapi_documents_every_route(client):
    schema = (await client.get("/openapi.json")).json()

    operations = [op for path in schema["paths"].values() for op in path.values()]
    assert len(operations) == 6
    assert all(op["summary"] and op["tags"] for op in operations)
