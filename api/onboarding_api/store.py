"""Persistência do laboratório de onboarding. Cada pedido tem uma revisão final."""

from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from onboarding import CONFLICT, POLICIES, build_checklist

PENDENTE = 'aguardando_aprovacao_humana'


class Conflito(ValueError):
    pass


class PedidoInexistente(LookupError):
    pass


def agora():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


class Pedidos:
    def __init__(self, db: Path):
        self.db = db

    def _conectar(self):
        connection = sqlite3.connect(self.db, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def iniciar(self):
        self.db.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conectar()) as connection, connection:
            connection.execute('''
                CREATE TABLE IF NOT EXISTS pedidos (
                    id TEXT PRIMARY KEY,
                    chave TEXT NOT NULL UNIQUE,
                    entrada TEXT NOT NULL,
                    plano TEXT NOT NULL,
                    criado_em TEXT NOT NULL,
                    decisao TEXT CHECK (decisao IN ('aprovado', 'rejeitado')),
                    revisado_em TEXT,
                    CHECK ((decisao IS NULL) = (revisado_em IS NULL))
                )
            ''')

    @staticmethod
    def _ler(linha):
        plano = json.loads(linha['plano'])
        return {
            'id': linha['id'],
            'entrada': json.loads(linha['entrada']),
            'status': linha['decisao'] or plano['status'],
            'plano': plano,
            'criado_em': linha['criado_em'],
            'revisao': None if linha['decisao'] is None else {
                'decisao': linha['decisao'], 'em': linha['revisado_em'],
            },
        }

    @staticmethod
    def _buscar(connection, pedido_id):
        linha = connection.execute('SELECT * FROM pedidos WHERE id = ?', (pedido_id,)).fetchone()
        if linha is None:
            raise PedidoInexistente('Pedido não encontrado.')
        return linha

    def criar(self, chave, entrada):
        entrada_json = json.dumps(entrada, sort_keys=True, ensure_ascii=False)
        with closing(self._conectar()) as connection, connection:
            connection.execute('BEGIN IMMEDIATE')
            linha = connection.execute('SELECT * FROM pedidos WHERE chave = ?', (chave,)).fetchone()
            if linha is not None:
                if linha['entrada'] != entrada_json:
                    raise Conflito('A chave já foi usada com outra entrada.')
                return self._ler(linha), False

            politicas = POLICIES + (CONFLICT,) if entrada['politicas'] == 'conflito' else POLICIES
            plano = build_checklist(entrada, politicas)
            pedido_id = str(uuid4())
            connection.execute(
                'INSERT INTO pedidos (id, chave, entrada, plano, criado_em) VALUES (?, ?, ?, ?, ?)',
                (pedido_id, chave, entrada_json, json.dumps(plano, ensure_ascii=False), agora()),
            )
            return self._ler(self._buscar(connection, pedido_id)), True

    def consultar(self, pedido_id):
        with closing(self._conectar()) as connection:
            return self._ler(self._buscar(connection, pedido_id))

    def revisar(self, pedido_id, decisao):
        with closing(self._conectar()) as connection, connection:
            connection.execute('BEGIN IMMEDIATE')
            linha = self._buscar(connection, pedido_id)
            pedido = self._ler(linha)
            if linha['decisao'] == decisao:
                return pedido
            if pedido['status'] != PENDENTE:
                raise Conflito('Somente pedidos aguardando aprovação aceitam uma nova decisão.')
            connection.execute(
                'UPDATE pedidos SET decisao = ?, revisado_em = ? WHERE id = ?',
                (decisao, agora(), pedido_id),
            )
            return self._ler(self._buscar(connection, pedido_id))
