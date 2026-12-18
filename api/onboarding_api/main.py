"""API local para o núcleo determinístico do projeto Estação Lume."""

from contextlib import asynccontextmanager
from datetime import date
from hmac import compare_digest
import os
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, field_validator

from onboarding_api.store import Conflito, PedidoInexistente, Pedidos


class Entrada(BaseModel):
    model_config = ConfigDict(extra='forbid')
    funcao: Literal['dados', 'atendimento'] | None = None
    inicio: date | None = None
    politicas: Literal['padrao', 'conflito'] = 'padrao'

    @field_validator('inicio', mode='before')
    @classmethod
    def validar_data(cls, valor):
        if valor is None:
            return valor
        if not isinstance(valor, str) or len(valor) != 10:
            raise ValueError('Informe uma data fictícia no formato AAAA-MM-DD.')
        data = date.fromisoformat(valor)
        if data.isoformat() != valor or not 2000 <= data.year <= 2099:
            raise ValueError('Informe uma data fictícia entre 2000 e 2099 no formato AAAA-MM-DD.')
        return data


class Revisao(BaseModel):
    model_config = ConfigDict(extra='forbid')
    decisao: Literal['aprovado', 'rejeitado']


bearer = HTTPBearer(auto_error=False)


def criar_app(db: Path | None = None, token_revisor: str | None = None):
    pedidos = Pedidos(db if db is not None else Path(os.getenv('ONBOARDING_DB', 'data/onboarding.sqlite3')))
    token = token_revisor if token_revisor is not None else os.getenv('ONBOARDING_REVIEW_TOKEN', '')

    @asynccontextmanager
    async def lifespan(_app):
        pedidos.iniciar()
        yield

    app = FastAPI(title='Estação Lume | Onboarding', lifespan=lifespan)

    @app.exception_handler(PedidoInexistente)
    async def inexistente(_request: Request, exc: PedidoInexistente):
        return JSONResponse({'detail': str(exc)}, status_code=404)

    @app.exception_handler(Conflito)
    async def conflito(_request: Request, exc: Conflito):
        return JSONResponse({'detail': str(exc)}, status_code=409)

    @app.post('/pedidos', status_code=201, responses={200: {'description': 'Reenvio idêntico'}})
    def criar(
        entrada: Entrada,
        response: Response,
        chave: Annotated[str, Header(alias='Idempotency-Key', min_length=1, max_length=80,
                                     pattern=r'^[A-Za-z0-9][A-Za-z0-9_-]*$')],
    ):
        pedido, criado = pedidos.criar(chave, entrada.model_dump(mode='json'))
        response.status_code = 201 if criado else 200
        response.headers['Location'] = f"/pedidos/{pedido['id']}"
        return pedido

    @app.get('/pedidos/{pedido_id}')
    def consultar(pedido_id: UUID):
        return pedidos.consultar(str(pedido_id))

    @app.post('/pedidos/{pedido_id}/revisao')
    def revisar(
        pedido_id: UUID,
        revisao: Revisao,
        credencial: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    ):
        if not token:
            raise HTTPException(503, 'A credencial de revisão ainda não foi configurada.')
        if credencial is None or not compare_digest(credencial.credentials.encode(), token.encode()):
            raise HTTPException(401, 'Use a credencial de revisão.', headers={'WWW-Authenticate': 'Bearer'})
        return pedidos.revisar(str(pedido_id), revisao.decisao)

    return app


app = criar_app()
