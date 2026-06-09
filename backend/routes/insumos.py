"""
Rotas de insumos (estoque) — CRUD.
Cada insumo retornado já vem com `dias_validade` e `status` (semáforo).
"""

from flask import Blueprint, jsonify, request

import db
from helpers import UNIDADES, dias_ate_validade, status_validade

bp = Blueprint("insumos", __name__)

CATEGORIAS = ["Proteína", "Estoque Seco", "Perecível"]


def com_status(insumo):
    """Acrescenta os campos calculados de validade ao insumo."""
    return {
        **insumo,
        "dias_validade": dias_ate_validade(insumo["validade"]),
        "status": status_validade(insumo["validade"]),
    }


@bp.route("", methods=["GET"], strict_slashes=False)
def listar():
    # GET /api/insumos?categoria=Proteína  -> lista (filtro opcional por categoria)
    categoria = request.args.get("categoria")
    if categoria:
        linhas = db.conn.execute(
            "SELECT * FROM insumos WHERE categoria = ? ORDER BY validade ASC", (categoria,)
        ).fetchall()
    else:
        linhas = db.conn.execute("SELECT * FROM insumos ORDER BY validade ASC").fetchall()
    return jsonify([com_status(l) for l in linhas])


@bp.route("", methods=["POST"], strict_slashes=False)
def criar():
    # POST /api/insumos  -> cadastra novo insumo
    body = request.get_json(silent=True) or {}
    nome = body.get("nome")
    categoria = body.get("categoria")
    quantidade = body.get("quantidade")
    unidade = body.get("unidade")
    validade = body.get("validade")

    if not nome or not categoria or not validade:
        return jsonify({"erro": "nome, categoria e validade são obrigatórios."}), 400
    if categoria not in CATEGORIAS:
        return jsonify({"erro": f"categoria deve ser uma de: {', '.join(CATEGORIAS)}."}), 400
    if unidade and unidade not in UNIDADES:
        return jsonify({"erro": f"unidade deve ser uma de: {', '.join(UNIDADES.keys())}."}), 400

    try:
        qtd = float(quantidade)
    except (TypeError, ValueError):
        qtd = 0

    cur = db.conn.execute(
        """INSERT INTO insumos (nome, categoria, quantidade, unidade, validade)
           VALUES (?, ?, ?, ?, ?)""",
        (nome, categoria, qtd, unidade or "un", validade),
    )
    db.conn.commit()

    novo = db.conn.execute("SELECT * FROM insumos WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(com_status(novo)), 201


@bp.route("/<int:insumo_id>", methods=["PUT"], strict_slashes=False)
def editar(insumo_id):
    # PUT /api/insumos/:id  -> edita (usado, por ex., para corrigir quantidade)
    body = request.get_json(silent=True) or {}
    atual = db.conn.execute("SELECT * FROM insumos WHERE id = ?", (insumo_id,)).fetchone()
    if not atual:
        return jsonify({"erro": "Insumo não encontrado."}), 404

    def coalesce(valor, padrao):
        return valor if valor is not None else padrao

    db.conn.execute(
        """UPDATE insumos
              SET nome = ?, categoria = ?, quantidade = ?, unidade = ?, validade = ?
            WHERE id = ?""",
        (
            coalesce(body.get("nome"), atual["nome"]),
            coalesce(body.get("categoria"), atual["categoria"]),
            coalesce(body.get("quantidade"), atual["quantidade"]),
            coalesce(body.get("unidade"), atual["unidade"]),
            coalesce(body.get("validade"), atual["validade"]),
            insumo_id,
        ),
    )
    db.conn.commit()

    atualizado = db.conn.execute("SELECT * FROM insumos WHERE id = ?", (insumo_id,)).fetchone()
    return jsonify(com_status(atualizado))


@bp.route("/<int:insumo_id>", methods=["DELETE"], strict_slashes=False)
def remover(insumo_id):
    # DELETE /api/insumos/:id
    cur = db.conn.execute("DELETE FROM insumos WHERE id = ?", (insumo_id,))
    db.conn.commit()
    if cur.rowcount == 0:
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return "", 204
