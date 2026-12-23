from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src import services
from src.database import get_session
from src.models import User
from src.schemas import (
    AccountIn,
    AccountOut,
    ErrorOut,
    StatementOut,
    TransactionIn,
    TransactionOut,
)
from src.security import get_current_user

router = APIRouter(
    prefix="/accounts",
    responses={401: {"model": ErrorOut, "description": "Não autenticado"}},
)

Session = Annotated[AsyncSession, Depends(get_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]
AccountId = Annotated[int, Path(gt=0, le=2**63 - 1, description="Número da conta.")]
Limit = Annotated[int, Query(ge=1, le=100, description="Quantos itens devolver.")]
Offset = Annotated[int, Query(ge=0, le=2**63 - 1, description="Quantos itens pular.")]
NOT_FOUND = {404: {"model": ErrorOut, "description": "Conta não encontrada"}}


@router.post(
    "",
    tags=["accounts"],
    status_code=status.HTTP_201_CREATED,
    response_model=AccountOut,
    summary="Abrir conta corrente",
)
async def create_account(data: AccountIn, session: Session, user: CurrentUser):
    account = await services.create_account(session, user.id, data.initial_deposit)
    return services.account_out(account)


@router.get(
    "",
    tags=["accounts"],
    response_model=list[AccountOut],
    summary="Listar minhas contas",
)
async def list_accounts(session: Session, user: CurrentUser, limit: Limit = 20, offset: Offset = 0):
    accounts = await services.list_accounts(session, user.id, limit, offset)
    return [services.account_out(account) for account in accounts]


@router.post(
    "/{account_id}/transactions",
    tags=["transactions"],
    status_code=status.HTTP_201_CREATED,
    response_model=TransactionOut,
    summary="Fazer depósito ou saque",
    responses={**NOT_FOUND, 409: {"model": ErrorOut, "description": "Saldo insuficiente"}},
)
async def create_transaction(
    account_id: AccountId, data: TransactionIn, session: Session, user: CurrentUser
):
    transaction = await services.create_transaction(
        session, user.id, account_id, data.type, data.amount
    )
    return services.transaction_out(transaction)


@router.get(
    "/{account_id}/transactions",
    tags=["transactions"],
    response_model=StatementOut,
    summary="Ver extrato",
    responses=NOT_FOUND,
)
async def get_statement(
    account_id: AccountId,
    session: Session,
    user: CurrentUser,
    limit: Limit = 50,
    offset: Offset = 0,
):
    return await services.get_statement(session, user.id, account_id, limit, offset)
