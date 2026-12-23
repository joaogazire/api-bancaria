from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src import security
from src.exceptions import (
    AccountNotFoundError,
    InsufficientFundsError,
    InvalidCredentialsError,
    UsernameTakenError,
)
from src.models import Account, Transaction, TransactionType, User
from src.schemas import AccountOut, StatementOut, TransactionOut


def to_cents(amount: Decimal) -> int:
    return int(amount * 100)


def from_cents(cents: int) -> Decimal:
    return Decimal(cents).scaleb(-2)


def account_out(account: Account) -> AccountOut:
    return AccountOut(
        id=account.id,
        balance=from_cents(account.balance_cents),
        created_at=account.created_at,
    )


def transaction_out(transaction: Transaction) -> TransactionOut:
    return TransactionOut(
        id=transaction.id,
        account_id=transaction.account_id,
        type=transaction.type,
        amount=from_cents(transaction.amount_cents),
        created_at=transaction.created_at,
    )


async def register_user(session: AsyncSession, username: str, password: str) -> User:
    user = User(username=username, password_hash=await security.hash_password(password))
    session.add(user)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise UsernameTakenError from None
    return user


async def authenticate(session: AsyncSession, username: str, password: str) -> User:
    user = await session.scalar(select(User).where(User.username == username))
    if user is None or not await security.verify_password(password, user.password_hash):
        raise InvalidCredentialsError
    return user


async def create_account(session: AsyncSession, user_id: int, initial_deposit: Decimal) -> Account:
    cents = to_cents(initial_deposit)
    account = Account(user_id=user_id, balance_cents=cents)
    session.add(account)
    if cents:
        await session.flush()
        session.add(
            Transaction(account_id=account.id, type=TransactionType.DEPOSIT, amount_cents=cents)
        )
    await session.commit()
    return account


async def list_accounts(
    session: AsyncSession, user_id: int, limit: int, offset: int
) -> list[Account]:
    query = (
        select(Account)
        .where(Account.user_id == user_id)
        .order_by(Account.id)
        .limit(limit)
        .offset(offset)
    )
    return list(await session.scalars(query))


async def get_account(session: AsyncSession, user_id: int, account_id: int) -> Account:
    # Conta de outra pessoa responde igual a conta inexistente.
    account = await session.scalar(
        select(Account).where(Account.id == account_id, Account.user_id == user_id)
    )
    if account is None:
        raise AccountNotFoundError
    return account


async def create_transaction(
    session: AsyncSession,
    user_id: int,
    account_id: int,
    kind: TransactionType,
    amount: Decimal,
) -> Transaction:
    await get_account(session, user_id, account_id)
    cents = to_cents(amount)

    statement = update(Account).where(Account.id == account_id)
    if kind is TransactionType.WITHDRAWAL:
        # Conferir o saldo e debitar em um só comando impede que dois saques
        # simultâneos gastem o mesmo dinheiro.
        statement = statement.where(Account.balance_cents >= cents).values(
            balance_cents=Account.balance_cents - cents
        )
    else:
        statement = statement.values(balance_cents=Account.balance_cents + cents)

    result = await session.execute(statement)
    if result.rowcount != 1:
        await session.rollback()
        raise InsufficientFundsError

    transaction = Transaction(account_id=account_id, type=kind, amount_cents=cents)
    session.add(transaction)
    await session.commit()  # saldo e transação são gravados juntos
    return transaction


async def get_statement(
    session: AsyncSession, user_id: int, account_id: int, limit: int, offset: int
) -> StatementOut:
    account = await get_account(session, user_id, account_id)
    total = await session.scalar(
        select(func.count()).select_from(Transaction).where(Transaction.account_id == account_id)
    )
    query = (
        select(Transaction)
        .where(Transaction.account_id == account_id)
        .order_by(Transaction.id)
        .limit(limit)
        .offset(offset)
    )
    transactions = await session.scalars(query)
    return StatementOut(
        account_id=account.id,
        balance=from_cents(account.balance_cents),
        total=total,
        transactions=[transaction_out(item) for item in transactions],
    )
