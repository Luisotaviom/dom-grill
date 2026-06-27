"""
Rota de sugestão de cardápio do dia — utiliza SugestorCardapio.
"""

from flask import Blueprint, jsonify, request

from repositories import SugestorCardapio

bp = Blueprint("sugestao", __name__)


@bp.route("", methods=["GET"], strict_slashes=False)
def sugerir():
    try:
        janela = int(request.args.get("janela"))
    except (TypeError, ValueError):
        janela = SugestorCardapio.JANELA_PADRAO
    if not janela:
        janela = SugestorCardapio.JANELA_PADRAO

    sugestor = SugestorCardapio(janela=janela)
    sugestoes = sugestor.sugerir()
    return jsonify({"janela": janela, "total": len(sugestoes), "sugestoes": sugestoes})
