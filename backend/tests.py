"""
Casos de teste — Dom Grill.
Execute com: python backend/tests.py
"""

import sys
import os
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import (
    Proteina, EstoqueSeco, Perecivel, Receita, Ingrediente,
    HistoricoCardapio, criar_insumo, Insumo
)
from helpers import converter, status_validade, dias_ate_validade
from repositories import SugestorCardapio


def _row_insumo(**kwargs):
    base = {"id": 1, "nome": "Teste", "quantidade": 5.0, "unidade": "kg", "validade": "2099-12-31"}
    base.update(kwargs)
    return base


# ---------------------------------------------------------------------------
# CT-01 a CT-05 — Herança e Polimorfismo (subtipos de Insumo)
# ---------------------------------------------------------------------------

class TestHerancaEPolimorfismo(unittest.TestCase):

    def test_CT01_proteina_categoria(self):
        """CT-01: Proteina.categoria deve retornar 'Proteína'."""
        p = Proteina(**_row_insumo())
        self.assertEqual(p.categoria, "Proteína")

    def test_CT02_estoque_seco_categoria(self):
        """CT-02: EstoqueSeco.categoria deve retornar 'Estoque Seco'."""
        e = EstoqueSeco(**_row_insumo())
        self.assertEqual(e.categoria, "Estoque Seco")

    def test_CT03_perecivel_categoria(self):
        """CT-03: Perecivel.categoria deve retornar 'Perecível'."""
        pv = Perecivel(**_row_insumo())
        self.assertEqual(pv.categoria, "Perecível")

    def test_CT04_insumo_e_instancia_da_base(self):
        """CT-04: Todo subtipo deve ser instância de Insumo (herança)."""
        for cls in (Proteina, EstoqueSeco, Perecivel):
            with self.subTest(cls=cls.__name__):
                self.assertIsInstance(cls(**_row_insumo()), Insumo)

    def test_CT05_insumo_abstrato_nao_instanciavel(self):
        """CT-05: Insumo não pode ser instanciado diretamente (abstração)."""
        with self.assertRaises(TypeError):
            Insumo(**_row_insumo())  # type: ignore


# ---------------------------------------------------------------------------
# CT-06 a CT-09 — Encapsulamento
# ---------------------------------------------------------------------------

class TestEncapsulamento(unittest.TestCase):

    def test_CT06_quantidade_setter_valido(self):
        """CT-06: Setter de quantidade aceita valores >= 0."""
        p = Proteina(**_row_insumo(quantidade=10))
        p.quantidade = 3.5
        self.assertAlmostEqual(p.quantidade, 3.5)

    def test_CT07_quantidade_setter_negativo(self):
        """CT-07: Setter de quantidade rejeita valor negativo."""
        p = Proteina(**_row_insumo())
        with self.assertRaises(ValueError):
            p.quantidade = -1

    def test_CT08_atributos_privados_nao_acessiveis_diretamente(self):
        """CT-08: Atributos _privados existem mas não são a API pública."""
        p = Proteina(**_row_insumo(nome="Frango"))
        self.assertEqual(p.nome, "Frango")
        self.assertTrue(hasattr(p, "_nome"))

    def test_CT09_disponibilidade_com_quantidade_zero(self):
        """CT-09: esta_disponivel() retorna False quando quantidade = 0."""
        p = Proteina(**_row_insumo(quantidade=0))
        self.assertFalse(p.esta_disponivel())


# ---------------------------------------------------------------------------
# CT-10 a CT-13 — Semáforo de validade
# ---------------------------------------------------------------------------

class TestSemaforoValidade(unittest.TestCase):

    def _validade(self, dias):
        return (date.today() + timedelta(days=dias)).isoformat()

    def test_CT10_status_verde(self):
        """CT-10: Validade > 5 dias -> status verde."""
        p = Proteina(**_row_insumo(validade=self._validade(10)))
        self.assertEqual(p.status, "verde")

    def test_CT11_status_amarelo(self):
        """CT-11: Validade entre 3 e 5 dias -> status amarelo."""
        p = Proteina(**_row_insumo(validade=self._validade(4)))
        self.assertEqual(p.status, "amarelo")

    def test_CT12_status_vermelho_proximo(self):
        """CT-12: Validade < 3 dias -> status vermelho."""
        p = Proteina(**_row_insumo(validade=self._validade(1)))
        self.assertEqual(p.status, "vermelho")

    def test_CT13_status_vencido(self):
        """CT-13: Produto vencido -> status vermelho."""
        p = Proteina(**_row_insumo(validade=self._validade(-5)))
        self.assertEqual(p.status, "vermelho")


# ---------------------------------------------------------------------------
# CT-14 a CT-16 — Factory criar_insumo
# ---------------------------------------------------------------------------

class TestFactory(unittest.TestCase):

    def test_CT14_factory_cria_proteina(self):
        """CT-14: criar_insumo com categoria Proteína retorna Proteina."""
        row = {**_row_insumo(), "categoria": "Proteína"}
        self.assertIsInstance(criar_insumo(row), Proteina)

    def test_CT15_factory_cria_estoque_seco(self):
        """CT-15: criar_insumo com categoria Estoque Seco retorna EstoqueSeco."""
        row = {**_row_insumo(), "categoria": "Estoque Seco"}
        self.assertIsInstance(criar_insumo(row), EstoqueSeco)

    def test_CT16_factory_categoria_invalida(self):
        """CT-16: criar_insumo com categoria inválida levanta ValueError."""
        row = {**_row_insumo(), "categoria": "Fruta"}
        with self.assertRaises(ValueError):
            criar_insumo(row)


# ---------------------------------------------------------------------------
# CT-17 a CT-21 — Conversão de unidades
# ---------------------------------------------------------------------------

class TestConversorUnidades(unittest.TestCase):

    def test_CT17_kg_para_g(self):
        """CT-17: 1 kg = 1000 g."""
        self.assertAlmostEqual(converter(1, "kg", "g"), 1000.0)

    def test_CT18_g_para_kg(self):
        """CT-18: 500 g = 0.5 kg."""
        self.assertAlmostEqual(converter(500, "g", "kg"), 0.5)

    def test_CT19_L_para_mL(self):
        """CT-19: 2 L = 2000 mL."""
        self.assertAlmostEqual(converter(2, "L", "mL"), 2000.0)

    def test_CT20_grandezas_incompativeis(self):
        """CT-20: Converter kg em L levanta ValueError (grandezas diferentes)."""
        with self.assertRaises(ValueError):
            converter(1, "kg", "L")

    def test_CT21_unidade_desconhecida(self):
        """CT-21: Unidade desconhecida levanta ValueError."""
        with self.assertRaises(ValueError):
            converter(1, "arroba", "kg")


# ---------------------------------------------------------------------------
# CT-22 a CT-24 — Modelo Receita
# ---------------------------------------------------------------------------

class TestReceita(unittest.TestCase):

    def test_CT22_receita_sem_ingredientes(self):
        """CT-22: Receita criada sem ingredientes tem lista vazia."""
        r = Receita(id=1, nome="Frango grelhado")
        self.assertEqual(r.ingredientes, [])

    def test_CT23_receita_to_dict_campos(self):
        """CT-23: to_dict() retorna id, nome e ingredientes."""
        r = Receita(id=1, nome="Frango grelhado")
        d = r.to_dict()
        self.assertEqual(d["id"], 1)
        self.assertEqual(d["nome"], "Frango grelhado")
        self.assertIn("ingredientes", d)

    def test_CT24_insumo_to_dict_contem_status(self):
        """CT-24: to_dict() de Insumo inclui dias_validade e status."""
        p = Proteina(**_row_insumo())
        d = p.to_dict()
        for campo in ("id", "nome", "categoria", "quantidade", "unidade",
                      "validade", "dias_validade", "status"):
            with self.subTest(campo=campo):
                self.assertIn(campo, d)


# ---------------------------------------------------------------------------
# CT-25 — Histórico
# ---------------------------------------------------------------------------

class TestHistorico(unittest.TestCase):

    def test_CT25_historico_to_dict(self):
        """CT-25: HistoricoCardapio.to_dict() retorna os campos esperados."""
        h = HistoricoCardapio(id=1, receita_id=2, receita_nome="Tilápia", data="2026-06-14")
        d = h.to_dict()
        self.assertEqual(d["id"], 1)
        self.assertEqual(d["receita_id"], 2)
        self.assertEqual(d["receita_nome"], "Tilápia")
        self.assertEqual(d["data"], "2026-06-14")


# ---------------------------------------------------------------------------
# CT-26 a CT-29 — Regra de disponibilidade da sugestão (estoque + validade)
# ---------------------------------------------------------------------------

class TestDisponibilidadeSugestao(unittest.TestCase):

    def _validade(self, dias):
        return (date.today() + timedelta(days=dias)).isoformat()

    def _ing(self, dias, estoque=5.0, necessaria=1.0):
        return {
            "quantidade_necessaria": necessaria, "unidade": "kg",
            "estoque": estoque, "unidade_estoque": "kg",
            "validade": self._validade(dias),
        }

    def test_CT26_ingrediente_vencido_indisponivel(self):
        """CT-26: Ingrediente vencido (validade no passado) não está disponível."""
        s = SugestorCardapio()
        self.assertFalse(s._disponivel(self._ing(dias=-1)))

    def test_CT27_ingrediente_vence_hoje_disponivel(self):
        """CT-27: Ingrediente que vence hoje (0 dias) ainda pode ser usado."""
        s = SugestorCardapio()
        self.assertTrue(s._disponivel(self._ing(dias=0)))

    def test_CT28_estoque_insuficiente_indisponivel(self):
        """CT-28: Validade ok mas estoque menor que o necessário -> indisponível."""
        s = SugestorCardapio()
        self.assertFalse(s._disponivel(self._ing(dias=10, estoque=0.5, necessaria=1.0)))

    def test_CT29_valido_e_com_estoque_disponivel(self):
        """CT-29: Validade futura e estoque suficiente -> disponível."""
        s = SugestorCardapio()
        self.assertTrue(s._disponivel(self._ing(dias=10, estoque=2.0, necessaria=1.0)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
