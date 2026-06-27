"""
Repositórios de dados — Dom Grill.

Demonstra Abstração e Herança:
  - Repositorio (ABC): contrato abstrato com listar() e buscar_por_id().
  - InsumosRepositorio, ReceitasRepositorio, HistoricoRepositorio: herdam
    de Repositorio e implementam os métodos concretos.
"""

from abc import ABC, abstractmethod
from datetime import date, timedelta

import db
from helpers import converter, dias_ate_validade, hoje_iso
from models import criar_insumo, Ingrediente, Receita, HistoricoCardapio, Desperdicio


# ---------------------------------------------------------------------------
# Contrato abstrato (Abstração)
# ---------------------------------------------------------------------------

class Repositorio(ABC):
    """Interface base para todos os repositórios. (Abstração)"""

    @abstractmethod
    def listar(self):
        """Retorna todos os registros."""

    @abstractmethod
    def buscar_por_id(self, id: int):
        """Retorna um registro pelo id, ou None se não existir."""


# ---------------------------------------------------------------------------
# Repositório de Insumos (Herança de Repositorio)
# ---------------------------------------------------------------------------

class InsumosRepositorio(Repositorio):

    def listar(self, categoria=None):
        if categoria:
            rows = db.conn.execute(
                "SELECT * FROM insumos WHERE categoria = ? ORDER BY validade ASC", (categoria,)
            ).fetchall()
        else:
            rows = db.conn.execute("SELECT * FROM insumos ORDER BY validade ASC").fetchall()
        return [criar_insumo(r) for r in rows]

    def buscar_por_id(self, id: int):
        row = db.conn.execute("SELECT * FROM insumos WHERE id = ?", (id,)).fetchone()
        return criar_insumo(row) if row else None

    def criar(self, nome, categoria, quantidade, unidade, validade, preco_unitario=0, estoque_minimo=0):
        cur = db.conn.execute(
            "INSERT INTO insumos (nome, categoria, quantidade, unidade, validade, preco_unitario, estoque_minimo) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (nome, categoria, float(quantidade), unidade, validade, float(preco_unitario or 0), float(estoque_minimo or 0)),
        )
        db.conn.commit()
        return self.buscar_por_id(cur.lastrowid)

    def atualizar(self, id: int, dados: dict):
        atual = self.buscar_por_id(id)
        if not atual:
            return None
        db.conn.execute(
            "UPDATE insumos SET nome=?, categoria=?, quantidade=?, unidade=?, validade=?, preco_unitario=?, estoque_minimo=? WHERE id=?",
            (
                dados.get("nome", atual.nome),
                dados.get("categoria", atual.categoria),
                dados.get("quantidade", atual.quantidade),
                dados.get("unidade", atual.unidade),
                dados.get("validade", atual.validade),
                float(dados.get("preco_unitario", atual.preco_unitario) or 0),
                float(dados.get("estoque_minimo", atual.estoque_minimo) or 0),
                id,
            ),
        )
        db.conn.commit()
        return self.buscar_por_id(id)

    def tem_saldo(self, insumo_id: int, quantidade: float, unidade: str) -> bool:
        """Diz se o estoque do insumo cobre `quantidade` (na unidade informada)."""
        insumo = self.buscar_por_id(insumo_id)
        if not insumo:
            return False
        necessario = converter(float(quantidade), unidade, insumo.unidade)
        return insumo.quantidade >= necessario

    def deduzir(self, insumo_id: int, quantidade: float, unidade: str):
        """Subtrai `quantidade` (na unidade da receita) do estoque do insumo."""
        insumo = self.buscar_por_id(insumo_id)
        if not insumo:
            return
        qtd_em_estoque = converter(float(quantidade), unidade, insumo.unidade)
        nova_qtd = max(0.0, insumo.quantidade - qtd_em_estoque)
        db.conn.execute("UPDATE insumos SET quantidade=? WHERE id=?", (nova_qtd, insumo_id))
        db.conn.commit()

    def remover(self, id: int) -> bool:
        cur = db.conn.execute("DELETE FROM insumos WHERE id = ?", (id,))
        db.conn.commit()
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Repositório de Receitas (Herança de Repositorio)
# ---------------------------------------------------------------------------

class ReceitasRepositorio(Repositorio):

    def _carregar_ingredientes(self, receita_id: int):
        rows = db.conn.execute(
            """SELECT ir.id, ir.insumo_id, i.nome AS insumo_nome,
                      i.unidade AS unidade_estoque, ir.unidade,
                      ir.quantidade_necessaria,
                      COALESCE(i.preco_unitario, 0) AS preco_insumo
                 FROM ingredientes_receita ir
                 JOIN insumos i ON i.id = ir.insumo_id
                WHERE ir.receita_id = ?""",
            (receita_id,),
        ).fetchall()
        return [
            Ingrediente(
                id=r["id"],
                insumo_id=r["insumo_id"],
                insumo_nome=r["insumo_nome"],
                quantidade_necessaria=r["quantidade_necessaria"],
                unidade=r["unidade"],
                unidade_estoque=r["unidade_estoque"],
                preco_insumo=r["preco_insumo"],
            )
            for r in rows
        ]

    def _build(self, row):
        return Receita(
            row["id"], row["nome"],
            self._carregar_ingredientes(row["id"]),
            preco_venda=row.get("preco_venda", 0),
        )

    def listar(self):
        rows = db.conn.execute("SELECT * FROM receitas ORDER BY nome ASC").fetchall()
        return [self._build(r) for r in rows]

    def buscar_por_id(self, id: int):
        row = db.conn.execute("SELECT * FROM receitas WHERE id = ?", (id,)).fetchone()
        return self._build(row) if row else None

    def _inserir_ingredientes(self, receita_id: int, ingredientes_data: list):
        for ing in ingredientes_data:
            insumo_row = db.conn.execute(
                "SELECT unidade FROM insumos WHERE id = ?", (ing["insumo_id"],)
            ).fetchone()
            db.conn.execute(
                """INSERT INTO ingredientes_receita
                   (receita_id, insumo_id, quantidade_necessaria, unidade)
                   VALUES (?, ?, ?, ?)""",
                (
                    receita_id,
                    ing["insumo_id"],
                    float(ing.get("quantidade_necessaria", 0)),
                    ing.get("unidade") or insumo_row["unidade"],
                ),
            )

    def criar(self, nome: str, ingredientes_data: list, preco_venda=0):
        cur = db.conn.execute(
            "INSERT INTO receitas (nome, preco_venda) VALUES (?, ?)",
            (nome, float(preco_venda or 0)),
        )
        receita_id = cur.lastrowid
        self._inserir_ingredientes(receita_id, ingredientes_data)
        db.conn.commit()
        return self.buscar_por_id(receita_id)

    def atualizar(self, id: int, nome: str, ingredientes_data: list, preco_venda=0):
        atual = self.buscar_por_id(id)
        if not atual:
            return None
        db.conn.execute(
            "UPDATE receitas SET nome=?, preco_venda=? WHERE id=?",
            (nome, float(preco_venda or 0), id),
        )
        # Substitui os ingredientes: apaga os antigos e insere os novos.
        db.conn.execute("DELETE FROM ingredientes_receita WHERE receita_id=?", (id,))
        self._inserir_ingredientes(id, ingredientes_data)
        db.conn.commit()
        return self.buscar_por_id(id)

    def remover(self, id: int) -> bool:
        cur = db.conn.execute("DELETE FROM receitas WHERE id = ?", (id,))
        db.conn.commit()
        return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Repositório de Histórico (Herança de Repositorio)
# ---------------------------------------------------------------------------

class HistoricoRepositorio(Repositorio):

    def listar(self):
        rows = db.conn.execute(
            """SELECT h.id, h.data, h.receita_id, r.nome AS receita_nome
                 FROM historico_cardapio h
                 JOIN receitas r ON r.id = h.receita_id
                ORDER BY h.data DESC, h.id DESC LIMIT 30"""
        ).fetchall()
        return [HistoricoCardapio(r["id"], r["receita_id"], r["receita_nome"], r["data"]) for r in rows]

    def buscar_por_id(self, id: int):
        row = db.conn.execute(
            """SELECT h.id, h.data, h.receita_id, r.nome AS receita_nome
                 FROM historico_cardapio h JOIN receitas r ON r.id = h.receita_id
                WHERE h.id = ?""",
            (id,),
        ).fetchone()
        return HistoricoCardapio(row["id"], row["receita_id"], row["receita_nome"], row["data"]) if row else None

    def registrar(self, receita_id: int, data: str = None):
        cur = db.conn.execute(
            "INSERT INTO historico_cardapio (receita_id, data) VALUES (?, ?)",
            (receita_id, data or hoje_iso()),
        )
        db.conn.commit()
        return self.buscar_por_id(cur.lastrowid)

    def receitas_na_janela(self, janela_dias: int) -> set:
        corte = (date.today() - timedelta(days=janela_dias)).isoformat()
        rows = db.conn.execute(
            "SELECT DISTINCT receita_id FROM historico_cardapio WHERE data >= ?", (corte,)
        ).fetchall()
        return {r["receita_id"] for r in rows}


# ---------------------------------------------------------------------------
# Repositório de Desperdício (Herança de Repositorio)
# ---------------------------------------------------------------------------

class DesperdicioRepositorio(Repositorio):

    def __init__(self):
        self._insumos_repo = InsumosRepositorio()

    def _build(self, r):
        return Desperdicio(
            id=r["id"], insumo_id=r["insumo_id"], insumo_nome=r["insumo_nome"],
            quantidade=r["quantidade"], unidade=r["unidade"], motivo=r["motivo"],
            valor_perdido=r["valor_perdido"], data=r["data"],
        )

    def listar(self):
        rows = db.conn.execute(
            "SELECT * FROM desperdicio ORDER BY data DESC, id DESC LIMIT 50"
        ).fetchall()
        return [self._build(r) for r in rows]

    def buscar_por_id(self, id: int):
        row = db.conn.execute("SELECT * FROM desperdicio WHERE id = ?", (id,)).fetchone()
        return self._build(row) if row else None

    def registrar(self, insumo_id: int, quantidade: float, unidade: str, motivo: str = "Vencido"):
        """Registra a perda, calcula o valor em R$ e dá baixa no estoque."""
        insumo = self._insumos_repo.buscar_por_id(insumo_id)
        if not insumo:
            return None
        qtd_estoque = converter(float(quantidade), unidade, insumo.unidade)
        valor = round(qtd_estoque * insumo.preco_unitario, 2)
        cur = db.conn.execute(
            """INSERT INTO desperdicio
               (insumo_id, insumo_nome, quantidade, unidade, motivo, valor_perdido, data)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (insumo_id, insumo.nome, float(quantidade), unidade, motivo, valor, hoje_iso()),
        )
        db.conn.commit()
        # Baixa no estoque: o que foi perdido sai do saldo.
        self._insumos_repo.deduzir(insumo_id, quantidade, unidade)
        return self.buscar_por_id(cur.lastrowid)

    def total_valor(self) -> float:
        row = db.conn.execute("SELECT COALESCE(SUM(valor_perdido), 0) AS t FROM desperdicio").fetchone()
        return round(row["t"], 2)


# ---------------------------------------------------------------------------
# Serviço de Lista de Compras
# ---------------------------------------------------------------------------

class ListaCompras:
    """
    Calcula o que comprar para repor o estoque. Para cada insumo, o alvo é o
    MAIOR entre (a) o necessário para fazer todas as receitas uma vez e
    (b) o estoque mínimo configurado. Se o estoque atual está abaixo do alvo,
    o insumo entra na lista com a diferença.
    """

    def __init__(self):
        self._receitas_repo = ReceitasRepositorio()
        self._insumos_repo = InsumosRepositorio()

    def calcular(self) -> list:
        # Necessidade total por insumo (na unidade do estoque) somando as receitas.
        necessidade = {}  # insumo_id -> quantidade necessária no estoque
        for receita in self._receitas_repo.listar():
            for ing in receita.ingredientes:
                em_estoque = converter(ing.quantidade_necessaria, ing.unidade, ing.unidade_estoque)
                necessidade[ing.insumo_id] = necessidade.get(ing.insumo_id, 0.0) + em_estoque

        compras = []
        for insumo in self._insumos_repo.listar():
            need_receitas = round(necessidade.get(insumo.id, 0.0), 3)
            minimo = insumo.estoque_minimo
            alvo = max(need_receitas, minimo)
            if alvo <= 0:
                continue
            falta = round(alvo - insumo.quantidade, 3)
            if falta <= 0:
                continue

            motivos = []
            if minimo > 0 and insumo.quantidade < minimo:
                motivos.append("abaixo do mínimo")
            if need_receitas > insumo.quantidade:
                motivos.append("falta p/ receitas")

            compras.append({
                "insumo_id": insumo.id,
                "nome": insumo.nome,
                "unidade": insumo.unidade,
                "necessario": round(alvo, 3),
                "em_estoque": round(insumo.quantidade, 3),
                "minimo": minimo,
                "comprar": falta,
                "custo_estimado": round(falta * insumo.preco_unitario, 2),
                "motivo": " · ".join(motivos) or "repor",
            })

        compras.sort(key=lambda c: c["nome"])
        return compras


# ---------------------------------------------------------------------------
# Serviço de Sugestão de Cardápio
# ---------------------------------------------------------------------------

class SugestorCardapio:
    """
    Sugere o cardápio do dia com base na disponibilidade e validade dos ingredientes.
    Compõe ReceitasRepositorio e HistoricoRepositorio (composição de objetos).
    """

    JANELA_PADRAO = 5

    def __init__(self, janela: int = JANELA_PADRAO):
        self._janela = janela
        self._receitas_repo = ReceitasRepositorio()
        self._historico_repo = HistoricoRepositorio()

    @property
    def janela(self) -> int:
        return self._janela

    def sugerir(self) -> list:
        bloqueadas = self._historico_repo.receitas_na_janela(self._janela)
        receitas = self._receitas_repo.listar()
        sugestoes = []

        for receita in receitas:
            if receita.id in bloqueadas or not receita.ingredientes:
                continue

            ingredientes_db = self._ingredientes_com_estoque(receita.id)
            if not ingredientes_db:
                continue
            if not all(self._disponivel(i) for i in ingredientes_db):
                continue

            prioridade = sum(dias_ate_validade(i["validade"]) for i in ingredientes_db)
            vencimento_mais_proximo = min(dias_ate_validade(i["validade"]) for i in ingredientes_db)

            custo_total = round(sum(ing.custo for ing in receita.ingredientes), 2)
            sugestoes.append({
                "receita_id": receita.id,
                "nome": receita.nome,
                "custo_total": custo_total,
                "prioridade": prioridade,
                "vencimento_mais_proximo": vencimento_mais_proximo,
                "ingredientes": [
                    {
                        "nome": i["insumo_nome"],
                        "necessario": i["quantidade_necessaria"],
                        "unidade": i["unidade"],
                        "estoque": i["estoque"],
                        "unidade_estoque": i["unidade_estoque"],
                        "dias_validade": dias_ate_validade(i["validade"]),
                    }
                    for i in ingredientes_db
                ],
            })

        sugestoes.sort(key=lambda s: s["prioridade"])
        return sugestoes

    def _ingredientes_com_estoque(self, receita_id: int) -> list:
        return db.conn.execute(
            """SELECT ir.quantidade_necessaria, ir.unidade,
                      i.nome AS insumo_nome, i.quantidade AS estoque,
                      i.unidade AS unidade_estoque, i.validade
                 FROM ingredientes_receita ir
                 JOIN insumos i ON i.id = ir.insumo_id
                WHERE ir.receita_id = ?""",
            (receita_id,),
        ).fetchall()

    def _disponivel(self, ing) -> bool:
        # Segurança alimentar: ingrediente vencido NÃO pode ser usado.
        if dias_ate_validade(ing["validade"]) < 0:
            return False
        if ing["estoque"] <= 0:
            return False
        necessario = converter(ing["quantidade_necessaria"], ing["unidade"], ing["unidade_estoque"])
        return ing["estoque"] >= necessario
