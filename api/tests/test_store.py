from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from onboarding_api.store import Conflito, PENDENTE, PedidoInexistente, Pedidos

ENTRADA = {'funcao': 'dados', 'inicio': '2027-01-11', 'politicas': 'padrao'}


class TestPedidos(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.db = Path(pasta.name) / 'pedidos.sqlite3'
        self.pedidos = Pedidos(self.db)
        self.pedidos.iniciar()

    def test_cria_checklist_do_nucleo_e_persiste_aprovacao(self):
        pedido, criado = self.pedidos.criar('chave-1', ENTRADA)
        self.assertTrue(criado)
        self.assertEqual(pedido['status'], PENDENTE)
        self.assertEqual([t['task_id'] for t in pedido['plano']['checklist']],
                         ['kit', 'ambiente', 'acolhimento', 'laboratorio'])
        aprovado = self.pedidos.revisar(pedido['id'], 'aprovado')
        self.assertEqual(aprovado['status'], 'aprovado')
        self.assertEqual(aprovado['plano'], pedido['plano'])
        self.assertEqual(Pedidos(self.db).consultar(pedido['id']), aprovado)
        repetido, criado = self.pedidos.criar('chave-1', ENTRADA)
        self.assertFalse(criado)
        self.assertEqual(repetido, aprovado)

    def test_reuso_concorrente_cria_um_pedido(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            resultados = list(pool.map(lambda _: self.pedidos.criar('mesma-chave', ENTRADA), range(8)))
        self.assertEqual(sum(criado for _, criado in resultados), 1)
        self.assertEqual(len({pedido['id'] for pedido, _ in resultados}), 1)

    def test_chave_reutilizada_com_outra_entrada_falha(self):
        self.pedidos.criar('chave-1', ENTRADA)
        with self.assertRaises(Conflito):
            self.pedidos.criar('chave-1', ENTRADA | {'funcao': 'atendimento'})

    def test_pedido_incompleto_ou_com_conflito_bloqueia_revisao(self):
        casos = [
            (ENTRADA | {'inicio': None}, 'esclarecimento_necessario'),
            (ENTRADA | {'politicas': 'conflito'}, 'conflito_de_politicas'),
        ]
        for i, (entrada, status) in enumerate(casos):
            with self.subTest(status=status):
                pedido, _ = self.pedidos.criar(f'chave-{i}', entrada)
                self.assertEqual(pedido['status'], status)
                self.assertEqual(pedido['plano']['checklist'], [])
                with self.assertRaises(Conflito):
                    self.pedidos.revisar(pedido['id'], 'aprovado')

    def test_revisoes_concorrentes_registram_uma_decisao(self):
        pedido, _ = self.pedidos.criar('revisao', ENTRADA)

        def revisar(decisao):
            try:
                return self.pedidos.revisar(pedido['id'], decisao)
            except Conflito:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = list(pool.map(revisar, ['aprovado', 'rejeitado']))
        vencedores = [resultado for resultado in resultados if resultado is not None]
        self.assertEqual(len(vencedores), 1)
        final = vencedores[0]
        self.assertEqual(self.pedidos.revisar(pedido['id'], final['status']), final)
        self.assertEqual(self.pedidos.consultar(pedido['id']), final)

    def test_pedido_inexistente(self):
        with self.assertRaises(PedidoInexistente):
            self.pedidos.consultar('inexistente')
