"""
Rotas de receitas (pratos) — CRUD.
Uma receita carrega sua lista de ingredientes (insumo + quantidade necessária).
"""

from flask import Blueprint, jsonify, request

import db
from helpers import dimensao_de

bp = Blueprint("receitas", __name__)


def ingredientes_da_receita(receita_id):
    """Busca os ingredientes de uma receita, já com o nome do insumo."""
    return db.conn.execute(
        """SELECT ir.id,
                  ir.insumo_id,
                  i.nome      AS insumo_nome,
                  i.unidade   AS unidade_estoque,
                  ir.unidade  AS unidade,
                  ir.quantidade_necessaria
             FROM ingredientes_receita ir
             JOIN insumos i ON i.id = ir.insumo_id
            WHERE ir.receita_id = ?""",
        (receita_id,),
    ).fetchall()


def receita_completa(receita):
    """Monta a receita completa (com ingredientes)."""
    return {**receita, "ingredientes": ingredientes_da_receita(receita["id"])}


@bp.route("", methods=["GET"], strict_slashes=False)
def listar():
    # GET /api/receitas  -> lista todas as receitas com seus ingredientes
    receitas = db.conn.execute("SELECT * FROM receitas ORDER BY nome ASC").fetchall()
    return jsonify([receita_completa(r) for r in receitas])


@bp.route("", methods=["POST"], strict_slashes=False)
def criar():
    # POST /api/receitas  -> cria uma receita e seus ingredientes
    # body: { nome, ingredientes: [{ insumo_id, quantidade_necessaria }] }
    body = request.get_json(silent=True) or {}
    nome = body.get("nome")
    ingredientes = body.get("ingredientes")

    if not nome:
        return jsonify({"erro": "nome é obrigatório."}), 400
    if not isinstance(ingredientes, list) or len(ingredientes) == 0:
        return jsonify({"erro": "a receita precisa de ao menos um ingrediente."}), 400

    # Valida cada ingrediente ANTES de inserir: a unidade pedida pela receita
    # precisa ser da mesma grandeza do insumo (ex.: insumo em kg só aceita mg/g/kg).
    for ing in ingredientes:
        insumo = db.conn.execute(
            "SELECT * FROM insumos WHERE id = ?", (ing.get("insumo_id"),)
        ).fetchone()
        if not insumo:
            return jsonify({"erro": f"Insumo {ing.get('insumo_id')} não existe."}), 400
        unidade_ing = ing.get("unidade") or insumo["unidade"]
        if dimensao_de(unidade_ing) != dimensao_de(insumo["unidade"]):
            return (
                jsonify(
                    {
                        "erro": f"\"{insumo['nome']}\" está em {insumo['unidade']}; "
                        f"a receita não pode pedir em {unidade_ing}."
                    }
                ),
                400,
            )

    cur = db.conn.execute("INSERT INTO receitas (nome) VALUES (?)", (nome,))
    receita_id = cur.lastrowid

    for ing in ingredientes:
        insumo = db.conn.execute(
            "SELECT unidade FROM insumos WHERE id = ?", (ing.get("insumo_id"),)
        ).fetchone()
        try:
            qtd = float(ing.get("quantidade_necessaria"))
        except (TypeError, ValueError):
            qtd = 0
        db.conn.execute(
            """INSERT INTO ingredientes_receita (receita_id, insumo_id, quantidade_necessaria, unidade)
               VALUES (?, ?, ?, ?)""",
            (receita_id, ing.get("insumo_id"), qtd, ing.get("unidade") or insumo["unidade"]),
        )
    db.conn.commit()

    receita = db.conn.execute("SELECT * FROM receitas WHERE id = ?", (receita_id,)).fetchone()
    return jsonify(receita_completa(receita)), 201


@bp.route("/<int:receita_id>", methods=["DELETE"], strict_slashes=False)
def remover(receita_id):
    # DELETE /api/receitas/:id  (apaga em cascata os ingredientes e o histórico)
    cur = db.conn.execute("DELETE FROM receitas WHERE id = ?", (receita_id,))
    db.conn.commit()
    if cur.rowcount == 0:
        return jsonify({"erro": "Receita não encontrada."}), 404
    return "", 204
