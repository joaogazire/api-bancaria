"""Erros de negócio, sem ligação com HTTP. A tradução para HTTP fica em main.py."""


class BusinessError(Exception):
    message = "Operação não permitida."

    def __str__(self) -> str:
        return self.message


class AccountNotFoundError(BusinessError):
    message = "Conta não encontrada."


class InsufficientFundsError(BusinessError):
    message = "Saldo insuficiente."


class UsernameTakenError(BusinessError):
    message = "Nome de usuário já cadastrado."


class InvalidCredentialsError(BusinessError):
    message = "Usuário ou senha incorretos."
