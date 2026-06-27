"""
Rotas de insumos (estoque) — CRUD.
Utiliza InsumosRepositorio para todas as operações de banco.
"""

from flask import Blueprint, jsonify, request

from helpers import UNIDADES
from repositories import InsumosRepositorio

bp = Blueprint("insumos", __name__)
_repo = InsumosRepositorio()

CATEGORIAS = ["Proteína", "Estoque Seco", "Perecível"]


@bp.route("", methods=["GET"], strict_slashes=False)
def listar():
    categoria = request.args.get("categoria")
    insumos = _repo.listar(categoria=categoria)
    return jsonify([i.to_dict() for i in insumos])


@bp.route("", methods=["POST"], strict_slashes=False)
def criar():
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

    try:
        preco = float(body.get("preco_unitario") or 0)
    except (TypeError, ValueError):
        preco = 0.0
    try:
        minimo = float(body.get("estoque_minimo") or 0)
    except (TypeError, ValueError):
        minimo = 0.0

    novo = _repo.criar(nome, categoria, qtd, unidade or "un", validade, preco, minimo)
    return jsonify(novo.to_dict()), 201


@bp.route("/<int:insumo_id>", methods=["PUT"], strict_slashes=False)
def editar(insumo_id):
    body = request.get_json(silent=True) or {}
    atualizado = _repo.atualizar(insumo_id, body)
    if not atualizado:
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return jsonify(atualizado.to_dict())


@bp.route("/<int:insumo_id>", methods=["DELETE"], strict_slashes=False)
def remover(insumo_id):
    if not _repo.remover(insumo_id):
        return jsonify({"erro": "Insumo não encontrado."}), 404
    return "", 204
