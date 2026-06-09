"""
Rotas de histórico de cardápio.
Registra qual prato foi servido em qual dia (base para bloquear repetições).
"""

from flask import Blueprint, jsonify, request

import db
from helpers import hoje_iso

bp = Blueprint("historico", __name__)


@bp.route("", methods=["GET"], strict_slashes=False)
def listar():
    # GET /api/historico  -> últimos registros (mais recentes primeiro)
    linhas = db.conn.execute(
        """SELECT h.id, h.data, h.receita_id, r.nome AS receita_nome
             FROM historico_cardapio h
             JOIN receitas r ON r.id = h.receita_id
            ORDER BY h.data DESC, h.id DESC
            LIMIT 30"""
    ).fetchall()
    return jsonify(linhas)


@bp.route("", methods=["POST"], strict_slashes=False)
def registrar():
    # POST /api/historico  -> marca um prato como servido (default: hoje)
    # body: { receita_id, data? }
    body = request.get_json(silent=True) or {}
    receita_id = body.get("receita_id")
    data = body.get("data")

    if not receita_id:
        return jsonify({"erro": "receita_id é obrigatório."}), 400

    receita = db.conn.execute("SELECT * FROM receitas WHERE id = ?", (receita_id,)).fetchone()
    if not receita:
        return jsonify({"erro": "Receita não encontrada."}), 404

    cur = db.conn.execute(
        "INSERT INTO historico_cardapio (receita_id, data) VALUES (?, ?)",
        (receita_id, data or hoje_iso()),
    )
    db.conn.commit()

    registro = db.conn.execute(
        """SELECT h.id, h.data, h.receita_id, r.nome AS receita_nome
             FROM historico_cardapio h
             JOIN receitas r ON r.id = h.receita_id
            WHERE h.id = ?""",
        (cur.lastrowid,),
    ).fetchone()

    return jsonify(registro), 201
