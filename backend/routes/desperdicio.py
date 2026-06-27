"""
Rotas de desperdício — registro de insumos perdidos (vencidos, estragados).
Utiliza DesperdicioRepositorio, que também dá baixa no estoque.
"""

from flask import Blueprint, jsonify, request

from helpers import UNIDADES
from repositories import DesperdicioRepositorio

bp = Blueprint("desperdicio", __name__)
_repo = DesperdicioRepositorio()


@bp.route("", methods=["GET"], strict_slashes=False)
def listar():
    return jsonify([d.to_dict() for d in _repo.listar()])


@bp.route("", methods=["POST"], strict_slashes=False)
def registrar():
    body = request.get_json(silent=True) or {}
    insumo_id = body.get("insumo_id")
    quantidade = body.get("quantidade")
    unidade = body.get("unidade")
    motivo = body.get("motivo") or "Vencido"

    if not insumo_id:
        return jsonify({"erro": "insumo_id é obrigatório."}), 400
    try:
        qtd = float(quantidade)
    except (TypeError, ValueError):
        qtd = 0
    if qtd <= 0:
        return jsonify({"erro": "quantidade deve ser maior que zero."}), 400
    if unidade and unidade not in UNIDADES:
        return jsonify({"erro": f"unidade deve ser uma de: {', '.join(UNIDADES.keys())}."}), 400

    registro = _repo.registrar(insumo_id, qtd, unidade or "un", motivo)
    if not registro:
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return jsonify(registro.to_dict()), 201
