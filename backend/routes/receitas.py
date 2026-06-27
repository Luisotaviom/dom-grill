"""
Rotas de receitas (pratos) — CRUD.
Utiliza ReceitasRepositorio para todas as operações de banco.
"""

from flask import Blueprint, jsonify, request

import db
from helpers import dimensao_de
from repositories import ReceitasRepositorio

bp = Blueprint("receitas", __name__)
_repo = ReceitasRepositorio()


@bp.route("", methods=["GET"], strict_slashes=False)
def listar():
    return jsonify([r.to_dict() for r in _repo.listar()])


def _validar(nome, ingredientes):
    """Valida nome e ingredientes. Retorna mensagem de erro ou None se ok."""
    if not nome:
        return "nome é obrigatório."
    if not isinstance(ingredientes, list) or len(ingredientes) == 0:
        return "a receita precisa de ao menos um ingrediente."
    # Cada unidade pedida pela receita precisa ser da mesma grandeza do insumo
    # (ex.: insumo em kg só aceita mg/g/kg).
    for ing in ingredientes:
        insumo = db.conn.execute(
            "SELECT * FROM insumos WHERE id = ?", (ing.get("insumo_id"),)
        ).fetchone()
        if not insumo:
            return f"Insumo {ing.get('insumo_id')} não existe."
        unidade_ing = ing.get("unidade") or insumo["unidade"]
        if dimensao_de(unidade_ing) != dimensao_de(insumo["unidade"]):
            return (
                f"\"{insumo['nome']}\" está em {insumo['unidade']}; "
                f"a receita não pode pedir em {unidade_ing}."
            )
    return None


@bp.route("", methods=["POST"], strict_slashes=False)
def criar():
    body = request.get_json(silent=True) or {}
    nome = body.get("nome")
    ingredientes = body.get("ingredientes")
    preco_venda = body.get("preco_venda") or 0

    erro = _validar(nome, ingredientes)
    if erro:
        return jsonify({"erro": erro}), 400

    nova = _repo.criar(nome, ingredientes, preco_venda)
    return jsonify(nova.to_dict()), 201


@bp.route("/<int:receita_id>", methods=["PUT"], strict_slashes=False)
def editar(receita_id):
    body = request.get_json(silent=True) or {}
    nome = body.get("nome")
    ingredientes = body.get("ingredientes")
    preco_venda = body.get("preco_venda") or 0

    erro = _validar(nome, ingredientes)
    if erro:
        return jsonify({"erro": erro}), 400

    atualizada = _repo.atualizar(receita_id, nome, ingredientes, preco_venda)
    if not atualizada:
        return jsonify({"erro": "Receita não encontrada."}), 404
    return jsonify(atualizada.to_dict())


@bp.route("/<int:receita_id>", methods=["DELETE"], strict_slashes=False)
def remover(receita_id):
    if not _repo.remover(receita_id):
        return jsonify({"erro": "Receita não encontrada."}), 404
    return "", 204
