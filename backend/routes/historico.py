"""
Rotas de histórico de cardápio.
Utiliza HistoricoRepositorio para todas as operações de banco.
"""

from flask import Blueprint, jsonify, request

from repositories import HistoricoRepositorio, InsumosRepositorio, ReceitasRepositorio

bp = Blueprint("historico", __name__)
_repo = HistoricoRepositorio()
_receitas_repo = ReceitasRepositorio()
_insumos_repo = InsumosRepositorio()


@bp.route("", methods=["GET"], strict_slashes=False)
def listar():
    return jsonify([h.to_dict() for h in _repo.listar()])


@bp.route("", methods=["POST"], strict_slashes=False)
def registrar():
    body = request.get_json(silent=True) or {}
    receita_id = body.get("receita_id")
    data = body.get("data")

    if not receita_id:
        return jsonify({"erro": "receita_id é obrigatório."}), 400

    receita = _receitas_repo.buscar_por_id(receita_id)
    if not receita:
        return jsonify({"erro": "Receita não encontrada."}), 404

    # Valida saldo ANTES de registrar: todos os ingredientes precisam ter estoque.
    faltando = [
        ing.insumo_nome
        for ing in receita.ingredientes
        if not _insumos_repo.tem_saldo(ing.insumo_id, ing.quantidade_necessaria, ing.unidade)
    ]
    if faltando:
        return jsonify({
            "erro": "Estoque insuficiente para: " + ", ".join(faltando) + "."
        }), 400

    registro = _repo.registrar(receita_id, data)

    # Baixa automática: deduz cada ingrediente do estoque.
    for ing in receita.ingredientes:
        _insumos_repo.deduzir(ing.insumo_id, ing.quantidade_necessaria, ing.unidade)

    return jsonify(registro.to_dict()), 201
