from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient

from onboarding_api.main import criar_app


class TestHTTP(unittest.TestCase):
    def test_fluxo_e_autorizacao(self):
        with TemporaryDirectory() as tmp, TestClient(criar_app(Path(tmp) / 'pedidos.db', 'token-teste')) as api:
            dados = {'funcao': 'dados', 'inicio': '2027-01-11'}
            chave = {'Idempotency-Key': 'lume-teste'}
            self.assertEqual(api.post('/pedidos', json=dados).status_code, 422)
            self.assertEqual(api.post('/pedidos', json=dados | {'inicio': 0}, headers=chave).status_code, 422)
            criado = api.post('/pedidos', json=dados, headers=chave)
            self.assertEqual(criado.status_code, 201, criado.text)
            caminho = criado.headers['Location']
            repetido = api.post('/pedidos', json=dados, headers=chave)
            self.assertEqual(repetido.status_code, 200)
            self.assertEqual(repetido.json(), criado.json())
            self.assertEqual(api.post('/pedidos', json=dados | {'funcao': 'atendimento'}, headers=chave).status_code, 409)
            self.assertEqual(api.get(caminho).json(), criado.json())
            revisao = caminho + '/revisao'
            decisao = {'decisao': 'aprovado'}
            self.assertEqual(api.post(revisao, json=decisao).status_code, 401)
            auth = {'Authorization': 'Bearer token-teste'}
            final = api.post(revisao, json=decisao, headers=auth)
            self.assertEqual(final.status_code, 200, final.text)
            self.assertEqual(final.json()['status'], 'aprovado')
            self.assertEqual(api.post(revisao, json={'decisao': 'rejeitado'}, headers=auth).status_code, 409)
