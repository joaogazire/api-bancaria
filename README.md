# API Bancária Assíncrona

API REST em FastAPI para depósitos, saques e extrato de contas correntes, com login por token JWT.

## Como rodar

Precisa do [uv](https://docs.astral.sh/uv/).

```bash
uv sync
cp .env.example .env
python3 -c "import secrets; print(secrets.token_hex(32))"   # cole o resultado em SECRET_KEY no .env
uv run uvicorn src.main:app --reload
```

A documentação interativa fica em <http://localhost:8000/docs>.

## Como testar

```bash
uv run pytest -v
```

## Rotas

| Método | Rota | O que faz | Token |
|---|---|---|---|
| POST | `/auth/register` | Cadastra um usuário | não |
| POST | `/auth/login` | Devolve o token JWT | não |
| POST | `/accounts` | Abre uma conta corrente | sim |
| GET | `/accounts` | Lista as suas contas | sim |
| POST | `/accounts/{account_id}/transactions` | Depósito ou saque | sim |
| GET | `/accounts/{account_id}/transactions` | Extrato | sim |

## Regras

- Valores precisam ser maiores que zero e ter no máximo 2 casas decimais.
- O saque não pode passar do saldo, mesmo com vários pedidos ao mesmo tempo.
- Cada usuário só vê e movimenta as próprias contas.
- O dinheiro é guardado em centavos inteiros, sem erro de arredondamento.
- Senhas são guardadas apenas como hash (scrypt).

## Estrutura

```
src/
  main.py        aplicação, documentação e tradução de erros
  routers/       rotas
  services.py    regras de negócio
  models.py      tabelas
  schemas.py     entrada e saída
  security.py    senha e JWT
  database.py    conexão assíncrona
  config.py      variáveis de ambiente
tests/           testes automatizados
```

## Fora do escopo

Não há deploy, migrações de banco (Alembic) nem limite de tentativas de login.
