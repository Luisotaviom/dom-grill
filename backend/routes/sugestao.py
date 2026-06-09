"""
Rota de sugestão de cardápio do dia (F3) — o coração do sistema.

Regras de negócio:
    1. Um prato só é sugerido se TODOS os seus ingredientes estão disponíveis
       na quantidade necessária (insumo com quantidade 0 não conta como disponível).
    2. A prioridade é dada pela soma dos dias até o vencimento dos ingredientes
       usados — quanto MENOR a soma, mais perto de vencer, MAIOR a prioridade.
    3. Não sugere pratos servidos dentro de uma janela de N dias (padrão 5,
       configurável via ?janela=N).
"""

from datetime import date, timedelta

from flask import Blueprint, jsonify, request

import db
from helpers import converter, dias_ate_validade

bp = Blueprint("sugestao", __name__)

JANELA_PADRAO = 5


@bp.route("", methods=["GET"], strict_slashes=False)
def sugerir():
    # GET /api/sugestao?janela=5
    try:
        janela = int(request.args.get("janela"))
    except (TypeError, ValueError):
        janela = JANELA_PADRAO
    if not janela:
        janela = JANELA_PADRAO

    # Receitas servidas dentro da janela -> bloqueadas (regra 3).
    corte_iso = (date.today() - timedelta(days=janela)).isoformat()
    bloqueadas = {
        linha["receita_id"]
        for linha in db.conn.execute(
            "SELECT DISTINCT receita_id FROM historico_cardapio WHERE data >= ?", (corte_iso,)
        ).fetchall()
    }

    receitas = db.conn.execute("SELECT * FROM receitas").fetchall()
    sugestoes = []

    for receita in receitas:
        if receita["id"] in bloqueadas:
            continue

        ingredientes = db.conn.execute(
            """SELECT ir.quantidade_necessaria,
                      ir.unidade   AS unidade,
                      i.nome       AS insumo_nome,
                      i.quantidade AS estoque,
                      i.unidade    AS unidade_estoque,
                      i.validade
                 FROM ingredientes_receita ir
                 JOIN insumos i ON i.id = ir.insumo_id
                WHERE ir.receita_id = ?""",
            (receita["id"],),
        ).fetchall()

        if len(ingredientes) == 0:
            continue

        # Regra 1: todos os ingredientes disponíveis na quantidade necessária.
        # A quantidade pedida pela receita é convertida para a unidade do estoque
        # (ex.: receita pede 100 g, estoque está em kg -> compara 0.1 kg).
        def disponivel(ing):
            if ing["estoque"] <= 0:
                return False
            necessario = converter(ing["quantidade_necessaria"], ing["unidade"], ing["unidade_estoque"])
            return ing["estoque"] >= necessario

        if not all(disponivel(ing) for ing in ingredientes):
            continue

        # Regra 2: prioridade = soma dos dias até o vencimento dos ingredientes.
        prioridade = sum(dias_ate_validade(ing["validade"]) for ing in ingredientes)

        # Dia de vencimento mais próximo entre os ingredientes (para exibir o motivo).
        vencimento_mais_proximo = min(dias_ate_validade(ing["validade"]) for ing in ingredientes)

        sugestoes.append(
            {
                "receita_id": receita["id"],
                "nome": receita["nome"],
                "prioridade": prioridade,
                "vencimento_mais_proximo": vencimento_mais_proximo,
                "ingredientes": [
                    {
                        "nome": ing["insumo_nome"],
                        "necessario": ing["quantidade_necessaria"],
                        "unidade": ing["unidade"],
                        "estoque": ing["estoque"],
                        "unidade_estoque": ing["unidade_estoque"],
                        "dias_validade": dias_ate_validade(ing["validade"]),
                    }
                    for ing in ingredientes
                ],
            }
        )

    # Menor soma (ingredientes vencendo antes) primeiro.
    sugestoes.sort(key=lambda s: s["prioridade"])

    return jsonify({"janela": janela, "total": len(sugestoes), "sugestoes": sugestoes})
