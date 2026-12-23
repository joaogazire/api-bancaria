from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field

from src.models import TransactionType

Amount = Annotated[
    Decimal,
    Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        description="Valor em reais, maior que zero, com no máximo 2 casas decimais.",
        examples=["100.00"],
    ),
]


class UserIn(BaseModel):
    username: str = Field(
        min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$", description="Nome de usuário."
    )
    password: str = Field(min_length=8, max_length=128, description="Senha, mínimo de 8 caracteres.")


class UserOut(BaseModel):
    id: int
    username: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class AccountIn(BaseModel):
    initial_deposit: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=12,
        decimal_places=2,
        description="Depósito de abertura. Se for maior que zero, aparece no extrato.",
        examples=["0.00"],
    )


class AccountOut(BaseModel):
    id: int
    balance: Decimal = Field(description="Saldo atual em reais.")
    created_at: datetime


class TransactionIn(BaseModel):
    type: TransactionType = Field(description="`deposit` (depósito) ou `withdrawal` (saque).")
    amount: Amount


class TransactionOut(BaseModel):
    id: int
    account_id: int
    type: TransactionType
    amount: Decimal
    created_at: datetime = Field(description="Data e hora em UTC.")


class StatementOut(BaseModel):
    account_id: int
    balance: Decimal = Field(description="Saldo atual em reais.")
    total: int = Field(description="Total de transações da conta.")
    transactions: list[TransactionOut] = Field(description="Da mais antiga para a mais recente.")


class ErrorOut(BaseModel):
    detail: str
